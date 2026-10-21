from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.time import now_local, today_local
from backend.models import Attendance, ClassSession, SessionParticipant


def _session_date(db: Session, session_id: int) -> date:
    session = db.get(ClassSession, session_id)
    if session is None:
        raise ValueError("Session not found")
    return session.started_at.date()


def get_attendance(
    db: Session,
    student_id: int,
    classroom_id: int | None = None,
    session_id: int | None = None,
):
    statement = select(Attendance).where(Attendance.student_id == student_id)
    if session_id is not None:
        statement = statement.where(Attendance.session_id == session_id)
    elif classroom_id is not None:
        statement = statement.where(
            Attendance.session_id.is_(None),
            Attendance.classroom_id == classroom_id,
            Attendance.attendance_date == today_local(),
        )
    else:
        statement = statement.where(
            Attendance.classroom_id.is_(None),
            Attendance.session_id.is_(None),
            Attendance.attendance_date == today_local(),
        )
    return db.scalar(statement)


def get_today_attendance(db: Session, student_id: int, classroom_id: int | None = None):
    return get_attendance(db, student_id, classroom_id)


def mark_attendance(
    db: Session,
    student_id: int,
    classroom_id: int | None = None,
    session_id: int | None = None,
    *,
    commit: bool = True,
):
    """Idempotently mark one student present for one session."""
    if session_id is not None and db.scalar(
        select(SessionParticipant.id).where(
            SessionParticipant.session_id == session_id,
            SessionParticipant.student_id == student_id,
        )
    ) is None:
        raise ValueError("Recognized student is outside the session's expected roster")
    existing = get_attendance(db, student_id, classroom_id, session_id)
    if existing is not None:
        if session_id is None:
            # Serialize with staff corrections and never let a later camera scan
            # overwrite an explicit present/absent/excused review decision.
            from backend.models.academic import AttendanceCorrection
            existing = db.scalar(select(Attendance).where(Attendance.id == existing.id).with_for_update().execution_options(populate_existing=True))
            if db.scalar(select(AttendanceCorrection.id).where(AttendanceCorrection.attendance_id == existing.id).limit(1)):
                return existing, False
        if existing.status != "present":
            existing.status = "present"
            db.flush()
            if commit:
                db.commit()
            return existing, True
        return existing, False

    attendance = Attendance(
        student_id=student_id,
        classroom_id=classroom_id,
        session_id=session_id,
        attendance_date=today_local() if session_id is None else _session_date(db, session_id),
        marked_at=now_local(),
        status="present",
    )
    db.add(attendance)
    try:
        db.flush()
        if commit:
            db.commit()
        db.refresh(attendance)
    except IntegrityError:
        db.rollback()
        existing = get_attendance(db, student_id, classroom_id, session_id)
        if existing is None:
            raise
        return existing, False
    return attendance, True


def finalize_session_attendance(db: Session, session_id: int):
    """Fill unseen roster members as absent after a successful camera session.

    Existing present, excused and corrected records are preserved. Repeating
    finalization cannot duplicate records or undo a teacher's correction.
    """
    session = db.get(ClassSession, session_id)
    if session is None:
        raise ValueError("Session not found")
    records = {row.student_id: row for row in db.scalars(
        select(Attendance).where(Attendance.session_id == session_id)
    )}
    expected_ids = db.scalars(
        select(SessionParticipant.student_id).where(SessionParticipant.session_id == session_id)
    ).all()
    for student_id in expected_ids:
        existing = records.get(student_id)
        if existing is not None:
            if existing.status == "pending":
                existing.status = "absent"
                existing.marked_at = now_local()
            continue
        db.add(Attendance(
            student_id=student_id,
            classroom_id=session.classroom_id,
            session_id=session.id,
            attendance_date=session.started_at.date(),
            marked_at=now_local(),
            status="absent",
        ))
    db.flush()
