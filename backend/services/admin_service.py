from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.models import Attendance, FaceEmbedding, Student


def delete_all_students(db: Session) -> int:
    """Delete all students and their dependent attendance/embedding rows."""
    student_ids = db.scalars(select(Student.id)).all()

    if not student_ids:
        return 0

    db.execute(delete(Attendance).where(Attendance.student_id.in_(student_ids)))
    db.execute(delete(FaceEmbedding).where(FaceEmbedding.student_id.in_(student_ids)))
    db.execute(delete(Student).where(Student.id.in_(student_ids)))
    db.commit()

    return len(student_ids)
