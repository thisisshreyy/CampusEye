import math

import pytest
from pydantic import ValidationError

from backend.schemas import AttendanceMarkRequest


def test_attendance_embedding_requires_at_least_one_value():
    request = AttendanceMarkRequest(embedding=[0.1, 0.2])
    assert request.embedding == [0.1, 0.2]


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_attendance_embedding_rejects_non_finite_values(value):
    with pytest.raises(ValidationError):
        AttendanceMarkRequest(embedding=[value])


def test_attendance_embedding_rejects_oversized_payload():
    with pytest.raises(ValidationError):
        AttendanceMarkRequest(embedding=[0.1] * 4097)
