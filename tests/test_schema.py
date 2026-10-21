from sqlalchemy import inspect

from backend.core.database import engine


def test_attendance_schema_contains_classroom_and_uniqueness_guards():
    inspector = inspect(engine)

    columns = {column["name"] for column in inspector.get_columns("attendance")}
    assert "classroom_id" in columns

    index_names = {index["name"] for index in inspector.get_indexes("attendance")}
    constraint_names = {
        constraint["name"] for constraint in inspector.get_unique_constraints("attendance")
    }

    assert "unique_student_legacy_unassigned_attendance" in index_names
    assert (
        "unique_student_session_attendance" in index_names
        or "unique_student_session_attendance" in constraint_names
    )
