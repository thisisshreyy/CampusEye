from datetime import date, datetime

from math import isfinite

from pydantic import BaseModel, Field, field_validator


class StudentRegistrationResponse(BaseModel):
    success: bool
    student_id: int | None = None
    roll_no: str | None = None
    name: str | None = None
    message: str


class StudentResponse(BaseModel):
    id: int
    roll_no: str
    name: str
    department: str
    year: str
    created_at: datetime


class AttendanceResult(BaseModel):
    recognized: bool
    student_id: int | None = None
    roll_no: str | None = None
    name: str | None = None
    score: float
    attendance_marked: bool
    message: str


class AttendanceMarkRequest(BaseModel):
    embedding: list[float] = Field(min_length=1, max_length=4096)
    classroom_id: int | None = None

    @field_validator("embedding")
    @classmethod
    def validate_embedding_values(cls, value: list[float]) -> list[float]:
        if not all(isfinite(item) for item in value):
            raise ValueError("Embedding values must be finite numbers")
        return value


class AttendanceRecordResponse(BaseModel):
    session_id: int | None = None
    reviewed: bool = False
    id: int
    student_id: int
    roll_no: str
    name: str
    attendance_date: date
    marked_at: datetime
    status: str
