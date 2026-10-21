from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.time import now_local
from backend.models import Attendance, ClassSession, Classroom, SessionParticipant, Student
from backend.models import RecognitionEvent

router = APIRouter(prefix="/sessions", tags=["Class sessions"])


class SessionCreate(BaseModel):
    classroom_id: int
    camera_url: str = Field(min_length=8, max_length=1000)
    student_ids: list[int] = Field(min_length=1, max_length=2000)

    @field_validator("camera_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        value = value.strip()
        if not value.lower().startswith("rtsp://"):
            raise ValueError("camera_url must be an RTSP URL")
        return value

    @field_validator("student_ids")
    @classmethod
    def validate_student_ids(cls, value: list[int]) -> list[int]:
        if any(student_id < 1 for student_id in value) or len(value) != len(set(value)):
            raise ValueError("Provide unique, positive expected student IDs")
        return value


class SessionResponse(BaseModel):
    id: int
    classroom_id: int
    started_at: datetime
    ended_at: datetime | None
    status: str
    camera_url: str
    worker_running: bool


def _redact_url(value: str) -> str:
    parts = urlsplit(value)
    # Camera credentials may be embedded in userinfo or query parameters.
    # Remove all userinfo/query/fragment values from API responses.
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"  # IPv6 netloc
    if parts.port:
        host += ":" + str(parts.port)
    return urlunsplit((parts.scheme, host, "/[stream-redacted]", "", ""))


def _response(session, cctv):
    return SessionResponse(
        id=session.id,
        classroom_id=session.classroom_id,
        started_at=session.started_at,
        ended_at=session.ended_at,
        status=session.status,
        camera_url=_redact_url(session.camera_url),
        worker_running=bool(cctv and cctv.status(session.id)),
    )


@router.post("/", response_model=SessionResponse)
def start_session(payload: SessionCreate, request: Request, db: Session = Depends(get_db)):
    classroom = db.get(Classroom, payload.classroom_id)
    if classroom is None:
        raise HTTPException(status_code=404, detail="Classroom not found")
    active = db.scalar(
        select(ClassSession).where(
            ClassSession.classroom_id == payload.classroom_id,
            ClassSession.status == "running",
        )
    )
    if active:
        raise HTTPException(status_code=409, detail="A session is already running for this classroom")

    expected_students = set(payload.student_ids)
    registered_students = set(db.scalars(
        select(Student.id).where(Student.id.in_(expected_students))
    ).all())
    if registered_students != expected_students:
        raise HTTPException(status_code=422, detail="Expected roster includes an unknown student")

    cctv = request.app.state.cctv_service
    # Keep the credential-bearing RTSP URL in the protected server-side database.
    # Responses redact credentials before crossing the API boundary.
    session = ClassSession(
        classroom_id=classroom.id,
        camera_url=payload.camera_url,
        status="running",
        started_at=now_local(),
    )
    db.add(session)
    db.flush()
    for student_id in sorted(expected_students):
        db.add(SessionParticipant(session_id=session.id, student_id=student_id))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A session is already running for this classroom") from exc
    db.refresh(session)
    try:
        cctv.start(session.id, payload.camera_url)
    except Exception as exc:
        session.status = "failed"
        session.ended_at = now_local()
        db.commit()
        raise HTTPException(status_code=502, detail="Unable to start CCTV stream") from exc
    return _response(session, cctv)


@router.post("/{session_id}/stop", response_model=SessionResponse)
def stop_session(session_id: int, request: Request, db: Session = Depends(get_db)):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    cctv = request.app.state.cctv_service
    try:
        cctv.stop(session_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=504, detail="CCTV worker did not stop cleanly") from exc
    db.refresh(session)
    # The worker finalizes only a fully observed, explicitly stopped session.
    # A failed or disconnected camera must never fabricate absences.
    if session.status == "running":
        session.status = "incomplete"
        session.ended_at = now_local()
        db.commit()
    return _response(session, cctv)


@router.get("/", response_model=list[SessionResponse])
def list_sessions(request: Request, db: Session = Depends(get_db)):
    cctv = request.app.state.cctv_service
    sessions = db.scalars(
        select(ClassSession).order_by(ClassSession.started_at.desc()).limit(50)
    ).all()
    return [_response(item, cctv) for item in sessions]


@router.get("/{session_id}/frame")
def session_frame(session_id: int, request: Request, db: Session = Depends(get_db)):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    cctv = request.app.state.cctv_service
    frame = cctv.latest_jpeg(session_id)
    if frame is None:
        raise HTTPException(status_code=503, detail="Camera frame is not available yet")
    return Response(
        content=frame,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store, max-age=0"},
    )


@router.get("/{session_id}/attendance")
def session_attendance(session_id: int, db: Session = Depends(get_db)):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    rows = db.execute(
        select(Attendance, Student)
        .join(Student, Student.id == Attendance.student_id)
        .where(Attendance.session_id == session_id)
        .order_by(Student.roll_no)
    ).all()
    return {
        "session_id": session_id,
        "classroom_id": session.classroom_id,
        "status": session.status,
        "records": [
            {
                "student_id": student.id,
                "roll_no": student.roll_no,
                "name": student.name,
                "status": attendance.status,
                "marked_at": attendance.marked_at,
            }
            for attendance, student in rows
        ],
    }


@router.get("/{session_id}/events")
def session_events(session_id: int, db: Session = Depends(get_db)):
    if db.get(ClassSession, session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    events = db.scalars(
        select(RecognitionEvent)
        .where(RecognitionEvent.session_id == session_id)
        .order_by(RecognitionEvent.observed_at.desc())
        .limit(500)
    ).all()
    return [
        {
            "id": event.id,
            "student_id": event.student_id,
            "track_id": event.track_id,
            "score": event.score,
            "confirmed": event.confirmed,
            "observed_at": event.observed_at,
            "message": event.message,
        }
        for event in events
    ]
