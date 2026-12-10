from datetime import datetime
import logging
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_staff
from backend.services.timetable_service import CLASSROOM_CLASSIFICATIONS
from backend.core.database import get_db
from backend.core.time import today_local
from backend.models import Attendance, Classroom, Student, ClassSession

router = APIRouter(prefix="/classrooms", tags=["Classrooms"])
logger = logging.getLogger(__name__)


class ClassroomCreate(BaseModel):
    room_number: str = Field(min_length=1, max_length=50)
    lecture: str = Field(default="Open session", max_length=150)
    start_time: str = Field(default="09:00", max_length=10)
    end_time: str = Field(default="10:00", max_length=10)
    camera_name: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def validate_times(self):
        if not self.room_number.strip():
            raise ValueError("Classroom number is required")

        time_pattern = re.compile(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
        if not time_pattern.fullmatch(self.start_time) or not time_pattern.fullmatch(self.end_time):
            raise ValueError("Times must use HH:MM format")

        start = datetime.strptime(self.start_time, "%H:%M").time()
        end = datetime.strptime(self.end_time, "%H:%M").time()

        if end <= start:
            raise ValueError("End time must be later than start time")

        return self


class ClassroomResponse(ClassroomCreate):
    id: int
    present_today: int
    present_students: list[dict]
    classification: str | None = None
    room_type: str | None = None
    category: str | None = None
    floor: str | None = None
    lectures_summary: str | None = None
    courses: list[dict] = Field(default_factory=list)
    display_label: str | None = None


def _response(db: Session, room: Classroom) -> ClassroomResponse:
    rows = db.execute(
        select(Attendance, Student)
        .join(Student, Student.id == Attendance.student_id)
        .where(Attendance.classroom_id == room.id, Attendance.attendance_date == today_local(), Attendance.status == "present")
        .order_by(Attendance.marked_at.desc())
    ).all()
    unique_students = {}
    for attendance, student in rows:
        unique_students.setdefault(student.id, {
            "student_id": student.id, "name": student.name,
            "roll_no": student.roll_no, "marked_at": attendance.marked_at,
        })
    meta = CLASSROOM_CLASSIFICATIONS.get(room.room_number, {})
    classification = meta.get("classification")
    room_type = meta.get("room_type")
    category = meta.get("category")
    floor = meta.get("floor")
    lectures_summary = meta.get("summary")
    courses = meta.get("courses", [])

    label = f"Room {room.room_number}"
    if classification:
        label += f" — {classification}"
    if floor:
        label += f" ({floor})"
    if lectures_summary:
        label += f" · {lectures_summary}"

    return ClassroomResponse(
        id=room.id,
        room_number=room.room_number,
        lecture=room.lecture,
        start_time=room.start_time,
        end_time=room.end_time,
        camera_name=room.camera_name,
        present_today=len(unique_students),
        present_students=list(unique_students.values()),
        classification=classification,
        room_type=room_type,
        category=category,
        floor=floor,
        lectures_summary=lectures_summary,
        courses=courses,
        display_label=label,
    )


@router.get("", response_model=list[ClassroomResponse])
def list_classrooms(db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    if db.query(Classroom).count() < 11:
        try:
            from backend.seed_timetable import seed as seed_timetable
            seed_timetable()
        except (SQLAlchemyError, RuntimeError, ValueError) as exc:
            logger.warning("Timetable auto-seed skipped: %s", exc)
    statement = select(Classroom).order_by(Classroom.room_number)
    result = [_response(db, room) for room in db.scalars(statement).all()]
    if user.role != "admin":
        for room in result:
            room.present_today = 0
            room.present_students = []
    return result


@router.post("", response_model=ClassroomResponse)
def create_classroom(payload: ClassroomCreate, db: Session = Depends(get_db)):
    room_number = payload.room_number.strip()
    if not room_number:
        raise HTTPException(status_code=422, detail="Classroom number is required")
    existing = db.scalar(select(Classroom).where(Classroom.room_number == room_number))
    if existing:
        raise HTTPException(status_code=409, detail="That classroom already exists")
    room = Classroom(
        room_number=room_number,
        lecture=payload.lecture.strip() or "Open session",
        start_time=payload.start_time,
        end_time=payload.end_time,
        camera_name=payload.camera_name,
    )
    db.add(room)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That classroom already exists") from exc
    db.refresh(room)
    return _response(db, room)


@router.put("/{classroom_id}", response_model=ClassroomResponse)
def update_classroom(classroom_id: int, payload: ClassroomCreate, db: Session = Depends(get_db)):
    room = db.get(Classroom, classroom_id)
    if not room:
        raise HTTPException(status_code=404, detail="Classroom not found")

    room_number = payload.room_number.strip()
    if not room_number:
        raise HTTPException(status_code=422, detail="Classroom number is required")

    existing = db.scalar(
        select(Classroom).where(
            Classroom.room_number == room_number,
            Classroom.id != classroom_id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="That classroom already exists")

    room.room_number = room_number
    room.lecture = payload.lecture.strip() or "Open session"
    room.start_time = payload.start_time
    room.end_time = payload.end_time
    room.camera_name = payload.camera_name
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That classroom already exists") from exc
    db.refresh(room)
    return _response(db, room)


@router.delete("/{classroom_id}")
def delete_classroom(classroom_id: int, db: Session = Depends(get_db)):
    room = db.get(Classroom, classroom_id)
    if not room:
        raise HTTPException(status_code=404, detail="Classroom not found")
    sessions_exist = db.scalar(select(ClassSession).where(ClassSession.classroom_id == classroom_id))
    if sessions_exist:
        raise HTTPException(status_code=409, detail="Classrooms with session history cannot be deleted; keep the history intact")
    classroom_attendance = db.scalars(
        select(Attendance).where(Attendance.classroom_id == classroom_id)
    ).all()

    for attendance in classroom_attendance:
        existing_unassigned = db.scalar(
            select(Attendance).where(
                Attendance.student_id == attendance.student_id,
                Attendance.attendance_date == attendance.attendance_date,
                Attendance.classroom_id.is_(None),
                Attendance.id != attendance.id,
            )
        )
        if existing_unassigned:
            db.delete(attendance)
        else:
            attendance.classroom_id = None

    # Apply attendance changes before deleting the parent row. PostgreSQL's
    # ON DELETE SET NULL action would otherwise attempt to null the same rows
    # again and can collide with the partial unique index for unassigned attendance.
    db.flush()
    db.delete(room)
    db.commit()
    return {"success": True, "message": "Classroom deleted"}
