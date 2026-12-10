from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from backend.core.database import Base, engine
from backend.models import Attendance, Camera, ClassSession, Classroom, FaceEmbedding, RecognitionEvent, SessionParticipant, Student, TimetableSlot  # noqa: F401


def main() -> None:
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    # Existing installations retain active accounts; only new public teacher
    # registrations enter the approval queue.
    account_columns = {column["name"] for column in inspector.get_columns("user_accounts")}
    with engine.begin() as connection:
        for name, definition in {
            "status": "VARCHAR(20) NOT NULL DEFAULT 'active'",
            "reviewed_by": "VARCHAR(100)",
            "reviewed_at": "TIMESTAMP",
        }.items():
            if name not in account_columns:
                connection.execute(text(f"ALTER TABLE user_accounts ADD COLUMN {name} {definition}"))

    attendance_columns = {column["name"] for column in inspector.get_columns("attendance")}
    if "classroom_id" not in attendance_columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE attendance ADD COLUMN classroom_id INTEGER REFERENCES classrooms(id) ON DELETE SET NULL"
            ))
    if "session_id" not in attendance_columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE attendance ADD COLUMN session_id INTEGER REFERENCES class_sessions(id) ON DELETE CASCADE"
            ))

    student_columns = {column["name"] for column in inspector.get_columns("students")}
    if "consent_recorded_at" not in student_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE students ADD COLUMN consent_recorded_at TIMESTAMP"))

    session_columns = {column["name"] for column in inspector.get_columns("class_sessions")}
    with engine.begin() as connection:
        for name, definition in {
            "source": "VARCHAR(20) NOT NULL DEFAULT 'cctv'",
            "scheduled_end_at": "TIMESTAMP",
            "last_frame_at": "TIMESTAMP",
        }.items():
            if name not in session_columns:
                connection.execute(text(f"ALTER TABLE class_sessions ADD COLUMN {name} {definition}"))

    if "section_id" not in session_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE class_sessions ADD COLUMN section_id INTEGER REFERENCES course_sections(id)"))

    with engine.begin() as connection:
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS unique_student_legacy_unassigned_attendance ON attendance (student_id, attendance_date) WHERE session_id IS NULL AND classroom_id IS NULL"))

    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE class_sessions ALTER COLUMN camera_url TYPE VARCHAR(4096)"))
            connection.execute(text("ALTER TABLE cameras ALTER COLUMN rtsp_url TYPE VARCHAR(4096)"))
            connection.execute(text("ALTER TABLE attendance DROP CONSTRAINT IF EXISTS unique_student_attendance"))
            connection.execute(text("ALTER TABLE attendance DROP CONSTRAINT IF EXISTS unique_student_classroom_attendance"))
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS unique_student_session_attendance ON attendance (student_id, attendance_date, session_id)"))
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS unique_student_legacy_unassigned_attendance ON attendance (student_id, attendance_date) WHERE session_id IS NULL AND classroom_id IS NULL"))
            # PostgreSQL treats NULL as distinct in composite UNIQUE constraints.
            # Deduplicate preexisting raced rows before creating a partial index
            # for manual classroom/day attendance. Preserve the earliest record.
            connection.execute(text("""
                WITH duplicates AS (
                    SELECT id, ROW_NUMBER() OVER (
                        PARTITION BY student_id, classroom_id, attendance_date
                        ORDER BY CASE WHEN status = 'present' THEN 0 ELSE 1 END,
                                 marked_at DESC, id DESC
                    ) AS rn
                    FROM attendance
                    WHERE session_id IS NULL AND classroom_id IS NOT NULL
                )
                DELETE FROM attendance AS attendance_row
                USING duplicates
                WHERE attendance_row.id = duplicates.id AND duplicates.rn > 1
            """))
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS unique_student_legacy_classroom_attendance ON attendance (student_id, classroom_id, attendance_date) WHERE session_id IS NULL AND classroom_id IS NOT NULL"))
            connection.execute(text("CREATE INDEX IF NOT EXISTS idx_attendance_session ON attendance (session_id)"))
            connection.execute(text("CREATE INDEX IF NOT EXISTS idx_attendance_student_date ON attendance (student_id, attendance_date)"))
            connection.execute(text("CREATE INDEX IF NOT EXISTS idx_recognition_events_session_observed ON recognition_events (session_id, observed_at DESC)"))
            # Repair historical races before installing the database-level
            # invariant that only one running session may exist per classroom.
            connection.execute(text("""
                WITH ranked AS (
                    SELECT id,
                           ROW_NUMBER() OVER (
                               PARTITION BY classroom_id
                               ORDER BY started_at DESC, id DESC
                           ) AS rn
                    FROM class_sessions
                    WHERE status = 'running'
                )
                UPDATE class_sessions AS session
                SET status = 'incomplete', ended_at = COALESCE(session.ended_at, session.started_at)
                FROM ranked
                WHERE session.id = ranked.id AND ranked.rn > 1
            """))
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS unique_running_classroom_session ON class_sessions (classroom_id) WHERE status = 'running'"))

    # Re-encrypt historical URLs with the primary key during deployment/rotation.
    # Keep the old key in CAMERA_ENCRYPTION_KEYS until this transaction succeeds.
    from backend.core.database import SessionLocal
    from backend.services.camera_security import protect_url, reveal_url
    with SessionLocal() as db:
        for row in db.query(Camera):
            row.rtsp_url = protect_url(reveal_url(row.rtsp_url))
        for row in db.query(ClassSession):
            row.camera_url = protect_url(reveal_url(row.camera_url))
        db.commit()
    from backend.seed_timetable import seed as seed_timetable
    try:
        seed_timetable()
        print("College timetable classrooms, courses, and demo data seeded.")
    except (SQLAlchemyError, RuntimeError, ValueError, OSError) as exc:
        print(f"Notice: Timetable seed check: {exc}")
    print("CampusEye database tables are ready.")


if __name__ == "__main__":
    main()
