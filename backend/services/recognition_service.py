from sqlalchemy.orm import Session

from ai.config import FACE_MATCH_THRESHOLD
from backend.services.attendance_service import mark_attendance
from backend.services.database_matcher import DatabaseFaceMatcher
from backend.services.student_service import get_student_by_id


class RecognitionService:
    def __init__(self, threshold=FACE_MATCH_THRESHOLD):
        self.matcher = DatabaseFaceMatcher(threshold=threshold)

    @property
    def _gallery_ids(self):
        return self.matcher._gallery_ids

    @_gallery_ids.setter
    def _gallery_ids(self, value):
        self.matcher._gallery_ids = value

    @property
    def _gallery_matrix(self):
        return self.matcher._gallery_matrix

    @_gallery_matrix.setter
    def _gallery_matrix(self, value):
        self.matcher._gallery_matrix = value

    def load_embeddings(self, db: Session):
        self.matcher.load_embeddings(db)

    def match(self, embedding):
        return self.matcher.match(embedding)

    def match_many(self, embeddings):
        return self.matcher.match_many(embeddings)

    def recognize_and_mark(self, db: Session, embedding, classroom_id: int | None = None):
        student_id, score = self.matcher.match(embedding)

        if student_id is None:
            return {
                "recognized": False,
                "student_id": None,
                "roll_no": None,
                "score": float(score),
                "attendance_marked": False,
                "message": "Unknown face",
            }

        student = get_student_by_id(db, student_id)
        if student is None:
            return {
                "recognized": False,
                "student_id": student_id,
                "roll_no": None,
                "score": float(score),
                "attendance_marked": False,
                "message": "Student not found in database",
            }

        attendance, created = mark_attendance(db, student.id, classroom_id)

        return {
            "recognized": True,
            "student_id": student.id,
            "roll_no": student.roll_no,
            "name": student.name,
            "score": float(score),
            "attendance_marked": created,
            "message": "Attendance marked" if created else ("Teacher-reviewed attendance preserved" if attendance.status != "present" else "Attendance already marked today"),
        }


