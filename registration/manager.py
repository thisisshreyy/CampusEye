from pathlib import Path

from ai.capture.register import FaceRegistrar

from backend.core.database import SessionLocal
from backend.services.student_service import (
    create_student,
    get_student_by_roll_no,
)
from backend.services.embedding_service import save_embedding


class RegistrationManager:

    def __init__(
        self,
        camera_source=0,
        samples_required=10,
        sample_interval=0.5
    ):
        self.registrar = FaceRegistrar(
            camera_source=camera_source,
            samples_required=samples_required,
            sample_interval=sample_interval
        )

        # Legacy storage.
        # We will remove this after PostgreSQL integration
        # is verified.
        self.student_file = Path("data/student.csv")
        self.faces_directory = Path("data/faces")

    def register(
        self,
        roll_no,
        name,
        department,
        year
    ):
        roll_no = roll_no.strip()
        name = name.strip()
        department = department.strip()
        year = year.strip()

        # Validate student information
        if not roll_no:
            return False, "Roll number cannot be empty"

        if not name:
            return False, "Name cannot be empty"

        if not department:
            return False, "Department cannot be empty"

        if not year:
            return False, "Year cannot be empty"

        # Open database session
        db = SessionLocal()

        try:
            # Check PostgreSQL for duplicate registration
            existing_student = get_student_by_roll_no(
                db,
                roll_no
            )

            if existing_student is not None:
                return False, "Roll number already registered"

            print()
            print("================================")
            print("      STUDENT REGISTRATION")
            print("================================")
            print(f"Roll No    : {roll_no}")
            print(f"Name       : {name}")
            print(f"Department : {department}")
            print(f"Year       : {year}")
            print("================================")
            print()

            # Capture face samples
            embeddings = self.registrar.capture_embeddings()

            if embeddings is None:
                return False, "Face registration cancelled or incomplete"

            # Create reference embedding
            try:
                reference_embedding = (
                    self.registrar.create_reference_embedding(
                        embeddings
                    )
                )
            except ValueError as error:
                return False, str(error)

            # Create student in database
            student = create_student(
                db,
                roll_no,
                name,
                department,
                year
            )

            # Save embedding in database
            save_embedding(
                db,
                student.id,
                reference_embedding
            )

            # Commit student + embedding together
            db.commit()

            # Keep legacy files temporarily
            self.registrar.save_embedding(
                roll_no,
                reference_embedding
            )

            self._save_student_csv(
                roll_no,
                name,
                department,
                year
            )

            return True, "Student registered successfully"

        except Exception as error:
            db.rollback()

            return False, f"Registration failed: {error}"

        finally:
            db.close()

    def _save_student_csv(
        self,
        roll_no,
        name,
        department,
        year
    ):
        import csv

        self.student_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        file_exists = self.student_file.exists()

        file_empty = (
            not file_exists
            or self.student_file.stat().st_size == 0
        )

        with open(
            self.student_file,
            "a",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "roll_no",
                    "name",
                    "department",
                    "year"
                ]
            )

            if file_empty:
                writer.writeheader()

            writer.writerow({
                "roll_no": roll_no,
                "name": name,
                "department": department,
                "year": year
            })