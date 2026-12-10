import pytest
from sqlalchemy.exc import IntegrityError

from backend.core.time import today_local
from backend.models import Attendance
from backend.services.attendance_service import mark_attendance


class FakeScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar(self, statement):
        return self.value


class FakeSession:
    def __init__(self, existing=None, fail_commit=False):
        self.existing = existing
        self.fail_commit = fail_commit
        self.added = []
        self.rolled_back = False
        self.flushed = False

    def scalar(self, statement):
        return self.existing

    def add(self, value):
        self.added.append(value)

    def get(self, model, value):
        return None

    def flush(self):
        self.flushed = True

    def commit(self):
        if self.fail_commit:
            self.fail_commit = False
            raise IntegrityError("duplicate", {}, Exception())

    def rollback(self):
        self.rolled_back = True
        self.existing = Attendance(
            id=1,
            student_id=7,
            attendance_date=today_local(),
            marked_at=None,
            status="present",
        )

    def refresh(self, value):
        value.id = 1


def test_existing_attendance_is_not_duplicated():
    existing = Attendance(
        id=1,
        student_id=7,
        attendance_date=today_local(),
        marked_at=None,
        status="present",
    )
    db = FakeSession(existing=existing)

    record, created = mark_attendance(db, 7)

    assert created is False
    assert record is existing
    assert db.added == []


def test_new_attendance_is_created():
    db = FakeSession()

    record, created = mark_attendance(db, 7)

    assert created is True
    assert isinstance(record, Attendance)
    assert record.student_id == 7
    assert record.attendance_date == today_local()
    assert record.status == "present"
    assert len(db.added) == 1


def test_unique_constraint_race_returns_existing_record():
    db = FakeSession(fail_commit=True)

    record, created = mark_attendance(db, 7)

    assert created is False
    assert record.student_id == 7
    assert db.rolled_back is True


def test_unexpected_commit_error_is_reraised():
    class BrokenSession(FakeSession):
        def commit(self):
            raise RuntimeError("database offline")

    db = BrokenSession()

    with pytest.raises(RuntimeError, match="database offline"):
        mark_attendance(db, 7)
