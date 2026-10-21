"""Staff-owned browser-camera lectures with server-enforced end times."""

from datetime import timedelta

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ai.config import MAX_UPLOAD_SIZE_MB
from backend.auth import CurrentUser, require_staff
from backend.core.database import get_db
from backend.core.time import now_local
from backend.models import ClassSession, SessionParticipant
from backend.models.academic import SectionEnrollment
from backend.routes.academic import section_access
from backend.routes.sessions import SessionResponse, _authorize_session, _response
from backend.services.enrollment_service import validate_upload

router = APIRouter(prefix="/sessions/device", tags=["Browser lectures"])


class DeviceLectureCreate(BaseModel):
    section_id: int
    classroom_id: int
    duration_minutes: int = Field(ge=1, le=480)


@router.post("", response_model=SessionResponse)
def start_device_lecture(payload: DeviceLectureCreate, request: Request, db: Session = Depends(get_db),
                         user: CurrentUser = Depends(require_staff)):
    """Snapshot the saved roster; camera choice never broadens teacher access."""
    section = section_access(db, payload.section_id, user)
    if section.classroom_id != payload.classroom_id:
        raise HTTPException(422, "Classroom does not match the selected course")
    roster = list(db.scalars(select(SectionEnrollment.student_id).where(SectionEnrollment.section_id == section.id)))
    if not roster:
        raise HTTPException(422, "Enroll students in this course before starting a lecture")
    if db.scalar(select(ClassSession.id).where(ClassSession.classroom_id == payload.classroom_id, ClassSession.status == "running")):
        raise HTTPException(409, "A lecture is already running in this classroom")
    now = now_local()
    session = ClassSession(classroom_id=payload.classroom_id, section_id=section.id,
                           source="device", camera_url="[browser device camera]", status="running",
                           started_at=now, scheduled_end_at=now + timedelta(minutes=payload.duration_minutes))
    try:
        db.add(session)
        db.flush()
        db.add_all([SessionParticipant(session_id=session.id, student_id=student_id) for student_id in roster])
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "A lecture is already running in this classroom") from exc
    try:
        request.app.state.device_lecture_service.register(session.id)
    except Exception as exc:
        session.status = "failed"
        session.ended_at = now_local()
        db.commit()
        raise HTTPException(503, "The browser lecture could not initialize") from exc
    return _response(session, request.app.state.cctv_service)


@router.post("/{session_id}/frame")
async def upload_device_frame(session_id: int, request: Request, file: UploadFile = File(...),
                              db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    """Accept a bounded image only for the caller's running browser lecture."""
    def authorize():
        session = db.get(ClassSession, session_id)
        if session is None:
            raise HTTPException(404, "Lecture not found")
        _authorize_session(db, session, user)
        if session.source != "device" or session.status != "running":
            raise HTTPException(409, "This lecture is no longer accepting browser frames")
        db.rollback()
    await run_in_threadpool(authorize)
    data = await file.read(MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1)
    error = validate_upload(file, data)
    if error:
        raise HTTPException(422, error)

    def process():
        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise HTTPException(422, "Invalid camera frame")
        try:
            return request.app.state.device_lecture_service.process_frame(session_id, image)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
    return await run_in_threadpool(process)
