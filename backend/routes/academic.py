"""Manage persistent class offerings, enrollments, and the private student portal."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, hash_password, require_admin, require_staff, require_user
from backend.core.database import get_db
from backend.models import Attendance, Classroom, Student
from backend.models.academic import CourseSection, SectionEnrollment, UserAccount
from backend.services.analytics_service import get_student_analytics, get_student_course_analytics
from backend.services.timetable_service import get_upcoming_lectures, get_today_schedule, CLASSROOM_CLASSIFICATIONS, TEACHER_PROFILES

router = APIRouter()
logger = logging.getLogger(__name__)


def section_access(db, section_id, user):
    """Staff members may run attendance lectures for college offerings."""
    section = db.scalar(select(CourseSection).where(CourseSection.id == section_id).with_for_update())
    if section is None:
        raise HTTPException(404, "Course section not found")
    return section


class AccountCreate(BaseModel):
    username: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.@-]+$")
    password: str
    role: str = Field(pattern="^(teacher|student)$")
    student_id: int | None = None


@router.post("/accounts", dependencies=[Depends(require_admin)])
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    import os

    if payload.username == os.getenv("ADMIN_USERNAME", "admin"):
        raise HTTPException(409, "Reserved administrator username")
    if payload.role == "student" and (
        not payload.student_id or not db.get(Student, payload.student_id)
    ):
        raise HTTPException(422, "Student accounts require a registered student")
    account = UserAccount(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role=payload.role,
        student_id=payload.student_id if payload.role == "student" else None,
    )
    db.add(account)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Username already exists") from exc
    return {"id": account.id, "username": account.username, "role": account.role}


@router.delete("/accounts/{account_id}", dependencies=[Depends(require_admin)])
def delete_account(account_id: int, db: Session = Depends(get_db)):
    account = db.get(UserAccount, account_id)
    if account is None:
        raise HTTPException(404, "Account not found")
    db.delete(account)
    db.commit()
    return {"deleted": True}


class SectionCreate(BaseModel):
    course: str = Field(min_length=1, max_length=150)
    section: str = Field(min_length=1, max_length=80)
    teacher_username: str = Field(min_length=1, max_length=100)
    classroom_id: int
    weekdays: list[int] = Field(min_length=1, max_length=7)
    start_time: str = Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    student_ids: list[int] = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def validate_schedule(self):
        if self.end_time <= self.start_time or any(day < 0 or day > 6 for day in self.weekdays):
            raise ValueError("Provide valid weekdays and an end time after the start time")
        if not self.course.strip() or not self.section.strip():
            raise ValueError("Course and section are required")
        return self


@router.get("/sections")
def sections(db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    if db.query(CourseSection).count() < 14:
        try:
            from backend.seed_timetable import seed as seed_timetable
            seed_timetable()
        except (SQLAlchemyError, RuntimeError, ValueError) as exc:
            logger.warning("Timetable auto-seed skipped: %s", exc)
    # All staff (admin and teachers) can see all scheduled course offerings with enriched metadata
    statement = select(CourseSection).order_by(CourseSection.course, CourseSection.section)
    items = list(db.scalars(statement).all())
    
    # Pre-fetch classrooms
    classrooms_by_id = {c.id: c for c in db.scalars(select(Classroom)).all()}
    
    result = []
    for item in items:
        teacher_info = TEACHER_PROFILES.get(item.teacher_username, (item.teacher_username, "", ""))
        teacher_name = teacher_info[0]
        teacher_code = teacher_info[1]
        
        classroom = classrooms_by_id.get(item.classroom_id)
        room_number = classroom.room_number if classroom else ""
        meta = CLASSROOM_CLASSIFICATIONS.get(room_number, {})
        classroom_name = meta.get("classification", f"Room {room_number}")
        category = meta.get("category", "")
        floor = meta.get("floor", "")
        
        is_mine = bool(user.role == "admin" or item.teacher_username == user.username)
        
        # Build comprehensive label for dropdown selection
        code_str = f" ({teacher_code})" if teacher_code else ""
        room_info = f"Room {room_number}" if room_number else "No room"
        cat_str = f" · {category}" if category else ""
        display_label = f"{item.course}{code_str} — {teacher_name} [{room_info}{cat_str} · {item.start_time}–{item.end_time}]"
        
        result.append({
            "id": item.id,
            "course": item.course,
            "section": item.section,
            "teacher_username": item.teacher_username,
            "teacher_name": teacher_name,
            "teacher_code": teacher_code,
            "classroom_id": item.classroom_id,
            "room_number": room_number,
            "classroom_name": classroom_name,
            "category": category,
            "floor": floor,
            "display_label": display_label,
            "is_mine": is_mine,
            "weekdays": item.weekdays,
            "start_time": item.start_time,
            "end_time": item.end_time,
            "student_ids": list(
                db.scalars(
                    select(SectionEnrollment.student_id).where(
                        SectionEnrollment.section_id == item.id
                    )
                )
            ),
        })
    return result


def save_section(payload, db, section=None):
    if not db.get(Classroom, payload.classroom_id):
        raise HTTPException(422, "Classroom not found")
    import os

    teacher = db.scalar(
        select(UserAccount).where(
            UserAccount.username == payload.teacher_username, UserAccount.role.in_(["teacher", "admin"]),
            UserAccount.status == "active"
        )
    )
    legacy_admin = os.getenv("ADMIN_PASSWORD") and payload.teacher_username == os.getenv("ADMIN_USERNAME", "admin")
    if not teacher and not legacy_admin:
        raise HTTPException(422, "Provision a teacher account before assigning a section")
    ids = set(payload.student_ids)
    if ids != set(db.scalars(select(Student.id).where(Student.id.in_(ids)))):
        raise HTTPException(422, "Roster contains an unknown student")
    section = section or CourseSection()
    for name in ("course", "section", "teacher_username", "classroom_id", "start_time", "end_time"):
        setattr(section, name, getattr(payload, name))
    section.weekdays = ",".join(str(day) for day in sorted(set(payload.weekdays)))
    db.add(section)
    try:
        db.flush()
        db.execute(delete(SectionEnrollment).where(SectionEnrollment.section_id == section.id))
        db.add_all(
            [SectionEnrollment(section_id=section.id, student_id=student_id) for student_id in ids]
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Course section already exists") from exc
    return {"id": section.id}


@router.post("/sections")
def create_section(payload: SectionCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    # Teacher identity is authoritative; a submitted username cannot grant
    # ownership to another account or change another teacher's assignment.
    if user.role == "teacher":
        payload = payload.model_copy(update={"teacher_username": user.username})
    return save_section(payload, db)


@router.put("/sections/{section_id}")
def update_section(section_id: int, payload: SectionCreate, db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    section = db.scalar(select(CourseSection).where(CourseSection.id == section_id).with_for_update())
    if section is None:
        raise HTTPException(404, "Course section not found")
    if user.role == "teacher":
        if section.teacher_username != user.username:
            raise HTTPException(403, "This course belongs to another teacher")
        payload = payload.model_copy(update={"teacher_username": user.username})
    from backend.models import ClassSession
    if db.scalar(select(ClassSession.id).where(ClassSession.section_id == section_id, ClassSession.status == "running")):
        raise HTTPException(409, "Stop the running lecture before changing its course or roster")
    return save_section(payload, db, section)


@router.get("/teaching/options")
def teaching_options(db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    """Expose only directory fields needed to select rooms and enroll students.

    Attendance histories, biometric templates and account credentials are not
    part of the directory; existing record-level authorization still applies.
    """
    return {"classrooms": [{"id": row.id, "room_number": row.room_number}
                           for row in db.scalars(select(Classroom).order_by(Classroom.room_number))],
            "students": [{"id": row.id, "name": row.name, "roll_no": row.roll_no}
                         for row in db.scalars(select(Student).order_by(Student.roll_no))]}


@router.get("/portal")
def student_portal(db: Session = Depends(get_db), user: CurrentUser = Depends(require_user)):
    """Return only the authenticated student's attendance and analytics."""
    if user.role != "student" or user.student_id is None:
        raise HTTPException(403, "Student account required")
    if db.get(Student, user.student_id) is None:
        raise HTTPException(403, "Student profile is no longer available")
    records = db.scalars(
        select(Attendance)
        .where(Attendance.student_id == user.student_id)
        .order_by(Attendance.attendance_date.desc())
    ).all()
    from backend.models import ClassSession
    reviewed_ids = set(db.scalars(select(ClassSession.id).where(ClassSession.status.in_(["completed", "reviewed"]))))
    # Enrollment is filtered by the signed identity, never a client student ID.
    courses = db.scalars(
        select(CourseSection).join(SectionEnrollment)
        .where(SectionEnrollment.student_id == user.student_id)
        .order_by(CourseSection.course, CourseSection.section)
    ).all()
    return {"analytics": get_student_analytics(db, user.student_id),
            "course_analytics": get_student_course_analytics(db, user.student_id),
            "upcoming_lectures": get_upcoming_lectures(db, user.student_id),
            "today_schedule": get_today_schedule(db, user.student_id),
            "courses": [{"id": course.id, "course": course.course,
                         "section": course.section, "start_time": course.start_time,
                         "end_time": course.end_time, "weekdays": course.weekdays}
                        for course in courses],
            "records": [{"session_id": row.session_id, "date": row.attendance_date,
                         "status": row.status, "reviewed": row.session_id in reviewed_ids} for row in records]}



class ConsentUpdate(BaseModel):
    consent: bool


@router.put("/students/{student_id}/consent", dependencies=[Depends(require_admin)])
def update_consent(
    student_id: int, payload: ConsentUpdate, request: Request, db: Session = Depends(get_db)
):
    """Record documented consent or immediately remove biometric templates on withdrawal."""
    from backend.models import FaceEmbedding
    from backend.core.time import now_local

    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(404, "Student not found")
    student.consent_recorded_at = now_local() if payload.consent else None
    if not payload.consent:
        db.execute(delete(FaceEmbedding).where(FaceEmbedding.student_id == student_id))
    db.commit()
    request.app.state.recognition_service.load_embeddings(db)
    return {"student_id": student_id, "consent_recorded_at": student.consent_recorded_at}


@router.get("/accounts", dependencies=[Depends(require_admin)])
def list_accounts(db: Session = Depends(get_db)):
    return [{"id": item.id, "username": item.username, "role": item.role, "student_id": item.student_id,
             "status": item.status, "reviewed_by": item.reviewed_by}
            for item in db.scalars(select(UserAccount).order_by(UserAccount.username))]


@router.get("/timetable")
def get_timetable(db: Session = Depends(get_db)):
    """Return the college timetable fed from the schedule."""
    from backend.services.timetable_service import get_full_timetable
    return get_full_timetable(db)
