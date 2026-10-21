import numpy as np

from backend.core.database import SessionLocal
from backend.services.database_matcher import DatabaseFaceMatcher
from backend.services.student_service import get_student_by_roll_no


def main():

    db = SessionLocal()

    try:

        student = get_student_by_roll_no(
            db,
            "Test_MANAGER_001"
        )

        if student is None:
            print("Test student not found.")
            return

        embedding_path = (
            "data/faces/Test_MANAGER_001/embedding.npy"
        )

        embedding = np.load(
            embedding_path
        )

        matcher = DatabaseFaceMatcher(
            threshold=0.45
        )

        matcher.load_embeddings(db)
        student_id, score = matcher.match(embedding)

        print("Database Matcher Result:")
        print("Student ID:", student_id)
        print("Expected ID:", student.id)
        print("Score:", score)
        print(
            "Correct:",
            student_id == student.id
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()