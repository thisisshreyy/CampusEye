from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.core.database import SessionLocal
from backend.models import Classroom
from backend.routes.classrooms import (
    ClassroomCreate,
    create_classroom,
    delete_classroom,
    update_classroom,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def _payload(room_number):
    return ClassroomCreate(
        room_number=room_number,
        lecture="Integration Test",
        start_time="09:00",
        end_time="10:00",
    )


def test_duplicate_classroom_creation_is_rejected(db):
    room_number = f"TEST-DUP-{uuid4().hex[:10]}"
    first = create_classroom(_payload(room_number), db)

    try:
        with pytest.raises(HTTPException) as exc_info:
            create_classroom(_payload(room_number), db)
        assert exc_info.value.status_code == 409
    finally:
        db.delete(db.get(Classroom, first.id))
        db.commit()


def test_duplicate_classroom_update_is_rejected(db):
    first_number = f"TEST-UPD-A-{uuid4().hex[:8]}"
    second_number = f"TEST-UPD-B-{uuid4().hex[:8]}"
    first = create_classroom(_payload(first_number), db)
    second = create_classroom(_payload(second_number), db)

    try:
        with pytest.raises(HTTPException) as exc_info:
            update_classroom(second.id, _payload(first_number), db)
        assert exc_info.value.status_code == 409
    finally:
        db.delete(db.get(Classroom, first.id))
        db.delete(db.get(Classroom, second.id))
        db.commit()


def test_missing_classroom_operations_return_not_found(db):
    missing_id = 2_147_483_647

    with pytest.raises(HTTPException) as update_exc:
        update_classroom(missing_id, _payload("TEST-MISSING"), db)
    assert update_exc.value.status_code == 404

    with pytest.raises(HTTPException) as delete_exc:
        delete_classroom(missing_id, db)
    assert delete_exc.value.status_code == 404
