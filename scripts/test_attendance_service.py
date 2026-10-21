from backend.core.database import SessionLocal
from backend.services.student_service import get_student_by_roll_no
from backend.services.attendance_service import mark_attendance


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

        attendance, created = mark_attendance(
            db,
            student.id
        )

        print(
            f"Student: {student.roll_no}"
        )

        print(
            f"Attendance ID: {attendance.id}"
        )

        print(
            f"Status: {attendance.status}"
        )

        print(
            f"New record: {created}"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
    