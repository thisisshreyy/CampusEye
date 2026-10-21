"""Staff review of existing device-camera marks; lecture review stays session-based."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_staff
from backend.core.database import get_db
from backend.models import Attendance, Classroom, Student
from backend.models.academic import AttendanceCorrection, CourseSection, SectionEnrollment

router = APIRouter(prefix="/reviews", tags=["Attendance review"])


def _visible_marks(user):
    """Teachers need both a room assignment and enrollment for the marked student."""
    statement = select(Attendance).where(Attendance.session_id.is_(None))
    if user.role != "admin":
        assigned = (
            select(CourseSection.id)
            .join(SectionEnrollment, SectionEnrollment.section_id == CourseSection.id)
            .where(
                CourseSection.teacher_username == user.username,
                CourseSection.classroom_id == Attendance.classroom_id,
                SectionEnrollment.student_id == Attendance.student_id,
            )
            .exists()
        )
        statement = statement.where(assigned)
    return statement


@router.get("/device")
def device_marks(db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    records = db.scalars(
        _visible_marks(user).where(Attendance.status == "absent")
        .order_by(Attendance.attendance_date.desc(), Attendance.id.desc())
        .limit(500)
    ).all()
    ids = [row.id for row in records]
    corrections = (
        db.scalars(
            select(AttendanceCorrection)
            .where(AttendanceCorrection.attendance_id.in_(ids))
            .order_by(AttendanceCorrection.id)
        ).all()
        if ids
        else []
    )
    latest = {row.attendance_id: row for row in corrections}
    result = []
    for row in records:
        student = db.get(Student, row.student_id)
        room = db.get(Classroom, row.classroom_id) if row.classroom_id else None
        review = latest.get(row.id)
        result.append(
            {
                "id": row.id,
                "student_id": row.student_id,
                "name": student.name,
                "roll_no": student.roll_no,
                "room": room.room_number if room else "Unassigned",
                "date": row.attendance_date,
                "status": row.status,
                "reviewed": review is not None,
                "actor": review.actor if review else None,
                "reason": review.reason if review else None,
            }
        )
    return result


class DeviceDecision(BaseModel):
    status: str = Field(pattern="^(present|excused)$")
    reason: str = Field(default="", max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value):
        if value.strip() and len(value.strip()) < 5:
            raise ValueError("Enter a meaningful reason for the review")
        return value.strip()


@router.put("/device/{attendance_id}")
def review_device_mark(
    attendance_id: int,
    payload: DeviceDecision,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    """Lock the mark while saving the decision and its before/after audit entry."""
    record = db.scalar(_visible_marks(user).where(Attendance.id == attendance_id).with_for_update())
    if record is None:
        raise HTTPException(404, "Attendance record not found or not assigned to you")
    if record.status != "absent":
        raise HTTPException(409, "Only absent students need teacher review")
    reason = payload.reason.strip() or (
        "Teacher verified the student was present despite missed camera recognition"
        if payload.status == "present" else "Teacher confirmed an excused absence"
    )
    db.add(
        AttendanceCorrection(
            attendance_id=record.id,
            actor=user.username,
            previous_status=record.status,
            status=payload.status,
            reason=reason,
        )
    )
    record.status = payload.status
    db.commit()
    return {
        "id": record.id,
        "status": record.status,
        "reviewed": True,
        "message": "Attendance review saved successfully",
    }
