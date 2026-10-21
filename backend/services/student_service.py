from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Student


def get_student_by_roll_no(
    db: Session,
    roll_no: str
):
    statement = select(Student).where(
        Student.roll_no == roll_no
    )

    return db.scalar(statement)


def get_student_by_id(
    db: Session,
    student_id: int
):
    statement = select(Student).where(
        Student.id == student_id
    )

    return db.scalar(statement)


def create_student(
    db: Session,
    roll_no: str,
    name: str,
    department: str,
    year: str
):
    student = Student(
        roll_no=roll_no,
        name=name,
        department=department,
        year=year
    )

    db.add(student)
    db.flush()

    return student