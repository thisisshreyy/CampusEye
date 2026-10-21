from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Attendance, Student


def list_students(db: Session):
    statement = select(Student).order_by(Student.roll_no)
    return db.scalars(statement).all()


def get_attendance_records(
    db: Session,
    attendance_date: date | None = None,
    roll_no: str | None = None,
):
    statement = (
        select(Attendance, Student)
        .join(Student, Attendance.student_id == Student.id)
        .order_by(Attendance.marked_at.desc())
    )

    if attendance_date is not None:
        statement = statement.where(Attendance.attendance_date == attendance_date)

    if roll_no:
        statement = statement.where(Student.roll_no == roll_no)

    return db.execute(statement).all()


def get_student_attendance(db: Session, student_id: int):
    statement = (
        select(Attendance)
        .where(Attendance.student_id == student_id)
        .order_by(Attendance.attendance_date.desc())
    )
    return db.scalars(statement).all()
