from uuid import uuid4

import pytest

from backend.core.database import SessionLocal
from backend.core.time import today_local
from backend.models import Attendance, Classroom, Student
from backend.routes.classrooms import delete_classroom
from backend.services.attendance_service import get_today_attendance, mark_attendance


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def _student(db):
    student = Student(
        roll_no=f"TEST-{uuid4().hex[:12]}",
        name="Database Test Student",
        department="TEST",
        year="1",
    )
    db.add(student)
    db.flush()
    return student


def _classroom(db, suffix):
    room = Classroom(
        room_number=f"TEST-{suffix}-{uuid4().hex[:8]}",
        lecture="Database Test",
        start_time="09:00",
        end_time="10:00",
    )
    db.add(room)
    db.flush()
    return room


def _cleanup(db, student_id, classroom_ids):
    db.query(Attendance).filter(Attendance.student_id == student_id).delete(
        synchronize_session=False
    )
    if classroom_ids:
        db.query(Classroom).filter(Classroom.id.in_(classroom_ids)).delete(
            synchronize_session=False
        )
    db.query(Student).filter(Student.id == student_id).delete(
        synchronize_session=False
    )
    db.commit()


def test_attendance_is_scoped_by_classroom(db):
    student = _student(db)
    room_a = _classroom(db, "A")
    room_b = _classroom(db, "B")
    try:
        unassigned, created = mark_attendance(db, student.id)
        assert created is True

        scoped_a, created = mark_attendance(db, student.id, room_a.id)
        assert created is True

        scoped_b, created = mark_attendance(db, student.id, room_b.id)
        assert created is True

        assert unassigned.classroom_id is None
        assert scoped_a.classroom_id == room_a.id
        assert scoped_b.classroom_id == room_b.id
        assert get_today_attendance(db, student.id) is unassigned
        assert get_today_attendance(db, student.id, room_a.id) is scoped_a
        assert get_today_attendance(db, student.id, room_b.id) is scoped_b
    finally:
        _cleanup(db, student.id, [room_a.id, room_b.id])


def test_attendance_is_idempotent_within_same_classroom(db):
    student = _student(db)
    room = _classroom(db, "IDEMPOTENT")
    try:
        first, created = mark_attendance(db, student.id, room.id)
        assert created is True

        second, created = mark_attendance(db, student.id, room.id)
        assert created is False
        assert second.id == first.id

        count = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == student.id,
                Attendance.attendance_date == today_local(),
                Attendance.classroom_id == room.id,
            )
            .count()
        )
        assert count == 1
    finally:
        _cleanup(db, student.id, [room.id])


def test_deleting_classroom_preserves_attendance_as_unassigned(db):
    student = _student(db)
    room = _classroom(db, "DELETE")
    attendance, created = mark_attendance(db, student.id, room.id)
    assert created is True

    delete_classroom(room.id, db)

    remaining = db.get(Attendance, attendance.id)
    assert remaining is not None
    assert remaining.classroom_id is None

    db.delete(remaining)
    db.delete(student)
    db.commit()


def test_deleting_classroom_removes_duplicate_when_unassigned_history_exists(db):
    student = _student(db)
    room = _classroom(db, "COLLISION")
    try:
        unassigned, created = mark_attendance(db, student.id)
        assert created is True
        scoped, created = mark_attendance(db, student.id, room.id)
        assert created is True

        delete_classroom(room.id, db)

        assert db.get(Attendance, unassigned.id) is not None
        assert db.get(Attendance, scoped.id) is None
    finally:
        db.query(Attendance).filter(Attendance.student_id == student.id).delete(
            synchronize_session=False
        )
        db.query(Classroom).filter(Classroom.id == room.id).delete(
            synchronize_session=False
        )
        db.query(Student).filter(Student.id == student.id).delete(
            synchronize_session=False
        )
        db.commit()
