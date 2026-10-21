import pytest
from pydantic import ValidationError

from backend.routes.classrooms import ClassroomCreate


def test_classroom_accepts_valid_schedule():
    payload = ClassroomCreate(
        room_number="A-204",
        lecture="Data Structures",
        start_time="09:00",
        end_time="10:00",
    )

    assert payload.start_time == "09:00"
    assert payload.end_time == "10:00"


@pytest.mark.parametrize(
    "start_time,end_time",
    [
        ("9:00", "10:00"),
        ("09:00", "10:00:00"),
        ("25:00", "26:00"),
        ("09:00", "08:59"),
        ("10:00", "10:00"),
    ],
)
def test_classroom_rejects_invalid_schedule(start_time, end_time):
    with pytest.raises(ValidationError):
        ClassroomCreate(
            room_number="A-204",
            lecture="Data Structures",
            start_time=start_time,
            end_time=end_time,
        )


def test_classroom_rejects_blank_room_number():
    with pytest.raises(ValidationError):
        ClassroomCreate(
            room_number="   ",
            lecture="Data Structures",
            start_time="09:00",
            end_time="10:00",
        )
