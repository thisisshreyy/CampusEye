from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.responses import Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_staff
from backend.routes.academic import section_access
from backend.models.academic import AttendanceReview, SectionEnrollment, CourseSection
from backend.services.excel_service import generate_session_excel, generate_all_sessions_excel
from backend.services.camera_security import protect_url, reveal_url, validate_camera_url
from backend.core.database import get_db
from backend.core.time import now_local
from backend.models import Attendance, ClassSession, Classroom, SessionParticipant, Student
from backend.models import RecognitionEvent

router = APIRouter(prefix="/sessions", tags=["Class sessions"])


class SessionCreate(BaseModel):
    classroom_id: int
    camera_url: str | None = Field(default=None, min_length=8, max_length=1000)
    camera_id: int | None = None
    section_id: int
    # Omission uses the saved course roster; an explicitly empty roster is invalid.
    student_ids: list[int] | None = Field(default=None, min_length=1)

    @field_validator("camera_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return validate_camera_url(value) if value else value

    @field_validator("student_ids")
    @classmethod
    def validate_student_ids(cls, value: list[int]) -> list[int]:
        if value is None:
            return value
        if any(student_id < 1 for student_id in value) or len(value) != len(set(value)):
            raise ValueError("Provide unique, positive expected student IDs")
        return value


class SessionResponse(BaseModel):
    id: int
    classroom_id: int
    section_id: int | None
    started_at: datetime
    ended_at: datetime | None
    status: str
    camera_url: str
    worker_running: bool
    source: str
    scheduled_end_at: datetime | None
    remaining_seconds: int | None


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
        section_id=session.section_id,
        started_at=session.started_at,
        ended_at=session.ended_at,
        status=session.status,
        camera_url="[protected camera stream]",
        worker_running=bool(cctv and cctv.status(session.id)),
        source=session.source,
        scheduled_end_at=session.scheduled_end_at,
        remaining_seconds=max(0, int((session.scheduled_end_at - now_local()).total_seconds())) if session.scheduled_end_at and session.status == "running" else None,
    )


@router.post("", response_model=SessionResponse)
def start_session(
    payload: SessionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    section = section_access(db, payload.section_id, user)
    if section.classroom_id != payload.classroom_id:
        raise HTTPException(422, "Classroom does not match the course section")
    from backend.models import Camera

    if payload.camera_id is not None:
        camera = db.get(Camera, payload.camera_id)
        if not camera or not camera.enabled or camera.classroom_id != payload.classroom_id:
            raise HTTPException(422, "Select an enabled camera belonging to this classroom")
        camera_url = reveal_url(camera.rtsp_url)
    elif user.role == "admin" and payload.camera_url:
        camera_url = payload.camera_url
    else:
        raise HTTPException(422, "Select a registered camera")
    camera_url = validate_camera_url(camera_url)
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
        raise HTTPException(
            status_code=409, detail="A session is already running for this classroom"
        )

    expected_students = set(
        db.scalars(
            select(SectionEnrollment.student_id).where(SectionEnrollment.section_id == section.id)
        )
    )
    if not expected_students:
        raise HTTPException(422, "The course section has no enrolled students")
    if payload.student_ids is not None and set(payload.student_ids) != expected_students:
        raise HTTPException(422, "The session roster must match the saved section enrollment")
    registered_students = set(
        db.scalars(select(Student.id).where(Student.id.in_(expected_students))).all()
    )
    if registered_students != expected_students:
        raise HTTPException(status_code=422, detail="Expected roster includes an unknown student")

    cctv = request.app.state.cctv_service
    # Keep the credential-bearing RTSP URL in the protected server-side database.
    # Responses redact credentials before crossing the API boundary.
    session = ClassSession(
        classroom_id=classroom.id,
        camera_url=protect_url(camera_url),
        section_id=section.id,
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
        raise HTTPException(
            status_code=409, detail="A session is already running for this classroom"
        ) from exc
    db.refresh(session)
    try:
        cctv.start(session.id, camera_url)
    except Exception as exc:
        session.status = "failed"
        session.ended_at = now_local()
        db.commit()
        raise HTTPException(status_code=502, detail="Unable to start CCTV stream") from exc
    return _response(session, cctv)


@router.post("/{session_id}/stop", response_model=SessionResponse)
def stop_session(
    session_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _authorize_session(db, session, user)
    cctv = request.app.state.cctv_service
    if session.source == "device":
        # End the browser capture through its own lifecycle, never the RTSP worker.
        db.rollback()
        request.app.state.device_lecture_service.finish(session_id)
        db.expire_all()
        return _response(db.get(ClassSession, session_id), cctv)
    try:
        cctv.stop(session_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=504, detail="CCTV worker did not stop cleanly") from exc
    db.refresh(session)
    # A missing worker cannot certify a complete capture; preserve its incomplete state.
    if session.status == "running":
        session.status = "incomplete"
        session.ended_at = now_local()
        db.commit()
    return _response(session, cctv)


@router.get("", response_model=list[SessionResponse])
def list_sessions(
    request: Request, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    cctv = request.app.state.cctv_service
    statement = select(ClassSession)
    if user.role != "admin":
        from backend.models.academic import CourseSection
        statement = statement.join(CourseSection).where(CourseSection.teacher_username == user.username)
    sessions = db.scalars(statement.order_by(ClassSession.started_at.desc()).limit(50)).all()
    return [_response(item, cctv) for item in sessions]



@router.get("/{session_id}/frame")
def session_frame(
    session_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _authorize_session(db, session, user)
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
def session_attendance(
    session_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _authorize_session(db, session, user)
    rows = db.execute(
        select(Student, Attendance)
        .join(SessionParticipant, SessionParticipant.student_id == Student.id)
        .outerjoin(
            Attendance,
            (Attendance.student_id == Student.id) & (Attendance.session_id == session_id),
        )
        .where(SessionParticipant.session_id == session_id)
        .order_by(Student.roll_no)
    ).all()
    return {
        "session_id": session_id,
        "status": session.status,
        "records": [
            {
                "student_id": student.id,
                "roll_no": student.roll_no,
                "name": student.name,
                "status": attendance.status if attendance else "pending",
                "marked_at": attendance.marked_at if attendance else None,
            }
            for student, attendance in rows
        ],
    }


@router.get("/{session_id}/export/excel")
def export_session_excel(
    session_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _authorize_session(db, session, user)

    course_section = db.get(CourseSection, session.section_id) if session.section_id else None
    classroom = db.get(Classroom, session.classroom_id) if session.classroom_id else None

    student_rows = db.execute(
        select(Student, Attendance)
        .join(SessionParticipant, SessionParticipant.student_id == Student.id)
        .outerjoin(
            Attendance,
            (Attendance.student_id == Student.id) & (Attendance.session_id == session_id),
        )
        .where(SessionParticipant.session_id == session_id)
        .order_by(Student.roll_no)
    ).all()

    reviews = db.scalars(
        select(AttendanceReview).where(AttendanceReview.session_id == session_id)
    ).all()

    excel_bytes = generate_session_excel(session, course_section, classroom, student_rows, reviews)
    raw_name = course_section.course if course_section else "Lecture"
    clean_name = "".join(c for c in raw_name if c.isalnum() or c in (" ", "-", "_")).strip().replace(" ", "_")
    date_str = session.started_at.strftime("%Y%m%d") if session.started_at else "session"
    filename = f"Attendance_Session_{session_id}_{clean_name}_{date_str}.xlsx"

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/export/excel")
def export_all_sessions_excel(
    db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    stmt = select(ClassSession).order_by(ClassSession.started_at.desc())
    if user.role != "admin":
        stmt = stmt.join(CourseSection, CourseSection.id == ClassSession.section_id).where(CourseSection.teacher_username == user.username)
    sessions = db.scalars(stmt).all()

    sessions_data = []
    for s in sessions:
        sec = db.get(CourseSection, s.section_id) if s.section_id else None
        room = db.get(Classroom, s.classroom_id) if s.classroom_id else None
        rows = db.execute(
            select(Student, Attendance)
            .join(SessionParticipant, SessionParticipant.student_id == Student.id)
            .outerjoin(
                Attendance,
                (Attendance.student_id == Student.id) & (Attendance.session_id == s.id),
            )
            .where(SessionParticipant.session_id == s.id)
            .order_by(Student.roll_no)
        ).all()
        sessions_data.append({
            "session": s,
            "course_section": sec,
            "classroom": room,
            "records": rows,
        })

    excel_bytes = generate_all_sessions_excel(sessions_data)
    filename = f"CampusEye_Attendance_All_Lectures_{now_local().strftime('%Y%m%d')}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{session_id}/events")
def session_events(
    session_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    _authorize_session(db, session, user)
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


def _owns_session(db, session, user):
    from backend.models.academic import CourseSection

    section = db.get(CourseSection, session.section_id) if session.section_id else None
    return bool(section and section.teacher_username == user.username)


def _authorize_session(db, session, user):
    if user.role != "admin" and not _owns_session(db, session, user):
        raise HTTPException(403, "This session belongs to another teacher")


class ReviewDecision(BaseModel):
    status: str = Field(pattern="^(present|excused)$")
    reason: str = Field(default="", max_length=500)


@router.put("/{session_id}/review/{student_id}")
def review_attendance(
    session_id: int,
    student_id: int,
    payload: ReviewDecision,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    """Apply a teacher decision atomically with its immutable correction history.

    The session lock serializes corrections with completion. Only an existing
    absence can be changed; automatic present marks need no teacher approval.
    """
    session = db.scalar(select(ClassSession).where(ClassSession.id == session_id).with_for_update())
    if session is None:
        raise HTTPException(404, "Session not found")
    _authorize_session(db, session, user)
    if session.status not in {"completed", "reviewed"}:
        raise HTTPException(409, "Finish a successful camera session before correcting absences")
    if not db.scalar(
        select(SessionParticipant.id).where(
            SessionParticipant.session_id == session_id, SessionParticipant.student_id == student_id
        )
    ):
        raise HTTPException(422, "Student is outside the session roster")
    attendance = db.scalar(
        select(Attendance).where(
            Attendance.session_id == session_id, Attendance.student_id == student_id
        )
    )
    if attendance is None or attendance.status != "absent":
        raise HTTPException(409, "Only absent students need teacher review")
    previous = attendance.status
    reason = payload.reason.strip() or (
        "Teacher verified the student was present despite missed camera recognition"
        if payload.status == "present" else "Teacher confirmed an excused absence"
    )
    attendance.status = payload.status
    attendance.marked_at = now_local()
    db.add(
        AttendanceReview(
            session_id=session_id,
            student_id=student_id,
            actor=user.username,
            previous_status=previous,
            status=payload.status,
            reason=reason,
        )
    )
    db.commit()
    return {"student_id": student_id, "status": attendance.status}


@router.post("/{session_id}/approve")
def approve_session(
    session_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    session = db.scalar(select(ClassSession).where(ClassSession.id == session_id).with_for_update())
    if session is None:
        raise HTTPException(404, "Session not found")
    _authorize_session(db, session, user)
    # Retain this endpoint for older stopped sessions. New successful sessions
    # finalize automatically and never require per-student approval.
    if session.status in {"completed", "reviewed"}:
        return {"session_id": session_id, "status": session.status}
    if session.status != "stopped":
        raise HTTPException(409, "Only a successfully stopped lecture can be finalized")
    from backend.services.attendance_service import finalize_session_attendance

    finalize_session_attendance(db, session_id)
    session.status = "completed"
    db.commit()
    return {"session_id": session_id, "status": session.status}


@router.get("/{session_id}/reviews")
def review_history(
    session_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)
):
    session = db.get(ClassSession, session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    _authorize_session(db, session, user)
    return list(
        db.scalars(
            select(AttendanceReview)
            .where(AttendanceReview.session_id == session_id)
            .order_by(AttendanceReview.id)
        )
    )
