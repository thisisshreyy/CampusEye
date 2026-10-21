"""Public signup and administrator review of teacher access."""

import hmac
import logging
import os
import re
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, hash_password, require_admin
from backend.core.database import get_db
from backend.core.time import now_local
from backend.models import FaceEmbedding, Student
from backend.models.academic import UserAccount

router = APIRouter(tags=["Registration"])
logger = logging.getLogger(__name__)


class Registration(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: SecretStr = Field(min_length=12, max_length=200)
    role: Literal["student", "teacher", "admin"]
    admin_token: SecretStr | None = None
    name: str = Field(default="", max_length=100)
    roll_no: str = Field(default="", max_length=50)
    department: str = Field(default="", max_length=100)
    year: str = Field(default="", max_length=20)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        """Ignore surrounding whitespace without changing the account identity."""
        if isinstance(value, str):
            value = value.strip()
            if not re.fullmatch(r"[A-Za-z0-9_.@-]+", value):
                raise ValueError("Username must contain only letters, numbers, dots, underscores, @ or hyphens")
        return value

    @field_validator("name", "roll_no", "department", "year")
    @classmethod
    def normalize_profile(cls, value):
        return value.strip()


def _create_registration(payload: Registration, db: Session, embeddings=None):
    """Create credentials atomically with a new, unclaimed student profile.

    Signup cannot attach to an existing roll number: knowing a roll number does
    not prove identity or authorize access to its private attendance history.
    Existing profiles can be linked by an administrator through provisioning.
    """
    if payload.role == "student" and embeddings is None:
        raise HTTPException(422, "Student signup requires 3 to 8 face photos and biometric consent. Use the student registration form.")
    if payload.role == "admin":
        expected = os.getenv("ADMIN_REGISTRATION_TOKEN") or os.getenv("ADMIN_API_TOKEN")
        if not expected:
            raise HTTPException(503, "Administrator registration is not configured")
        supplied = payload.admin_token.get_secret_value() if payload.admin_token else ""
        if not hmac.compare_digest(supplied.encode(), expected.encode()):
            raise HTTPException(403, "A valid administrator registration token is required")
    if os.getenv("ADMIN_PASSWORD") and payload.username == os.getenv("ADMIN_USERNAME", "admin"):
        raise HTTPException(409, "This username is reserved for the existing administrator")
    if db.scalar(select(UserAccount.id).where(UserAccount.username == payload.username)):
        raise HTTPException(409, "Username already exists")
    student = None
    if payload.role == "student":
        if not all((payload.name, payload.roll_no, payload.department, payload.year)):
            raise HTTPException(422, "Name, roll number, department and year are required")
        if db.scalar(select(Student.id).where(Student.roll_no == payload.roll_no)):
            raise HTTPException(409, "This roll number is already registered. Ask an administrator to link your account.")
        student = Student(name=payload.name, roll_no=payload.roll_no, department=payload.department, year=payload.year)
        student.consent_recorded_at = now_local()
        db.add(student)
    try:
        db.flush()
        if student is not None:
            import numpy as np

            db.add_all([FaceEmbedding(student_id=student.id, embedding=np.asarray(item, dtype=np.float32).tobytes(), created_at=now_local()) for item in embeddings])
        account = UserAccount(username=payload.username, password_hash=hash_password(payload.password.get_secret_value()),
                              role=payload.role, status="pending" if payload.role == "teacher" else "active",
                              student_id=student.id if student else None)
        db.add(account)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Username or roll number is already registered") from exc
    return {"success": True, "username": account.username, "role": account.role, "status": account.status,
            "name": student.name if student else None, "roll_no": student.roll_no if student else None,
            "message": "Registration submitted. An administrator must approve your teacher account before you can sign in." if account.status == "pending" else "Account created. You can now sign in."}


@router.post("/auth/register", status_code=201)
def register(payload: Registration, db: Session = Depends(get_db)):
    """Register teachers and token-authorized administrators using JSON."""
    return _create_registration(payload, db)


@router.post("/auth/register/student", status_code=201)
async def register_student_account(
    request: Request,
    registration: str = Form(...),
    consent: bool = Form(False),
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Create a student login, profile and consented enrollment in one transaction.

    Public signup never links an existing student. Photo validation happens
    before persistence; only derived face embeddings are retained in the DB.
    """
    if not consent:
        raise HTTPException(422, "Informed biometric consent is required before processing enrollment images")
    try:
        payload = Registration.model_validate_json(registration)
    except ValidationError as exc:
        # Return actionable field errors without echoing submitted credentials.
        raise HTTPException(422, detail=[{"loc": ["body", *item["loc"]], "msg": item["msg"], "type": item["type"]} for item in exc.errors()]) from exc
    if payload.role != "student":
        raise HTTPException(422, "This registration form creates student accounts only")
    if not all((payload.name, payload.roll_no, payload.department, payload.year)):
        raise HTTPException(422, "Name, roll number, department and year are required")
    from starlette.concurrency import run_in_threadpool
    from backend.services.enrollment_service import extract_enrollment_samples

    def check_available():
        if db.scalar(select(UserAccount.id).where(UserAccount.username == payload.username)):
            raise HTTPException(409, "Username already exists")
        if db.scalar(select(Student.id).where(Student.roll_no == payload.roll_no)):
            raise HTTPException(409, "This roll number is already registered. Ask an administrator to link your account.")

    await run_in_threadpool(check_available)
    if not getattr(request.app.state, "ai_ready", False):
        raise HTTPException(503, "Photo enrollment is not ready. Please try again shortly.")
    embeddings = await extract_enrollment_samples(files, request.app.state)
    result = await run_in_threadpool(_create_registration, payload, db, embeddings)

    def refresh_gallery():
        from backend.core.database import SessionLocal

        with SessionLocal() as gallery_db:
            request.app.state.recognition_service.load_embeddings(gallery_db)

    try:
        await run_in_threadpool(refresh_gallery)
        result["message"] = f"Account created with {len(embeddings)} face samples. You can now sign in."
    except Exception:
        # The registration is already committed; report it as saved so retrying
        # cannot mislead the student into attempting a duplicate registration.
        logger.exception("Student enrollment saved but recognition gallery refresh failed")
        result["message"] = "Your account and photos are saved. You can sign in, but an administrator must refresh recognition before camera attendance is available."
    return result


class AccountDecision(BaseModel):
    status: Literal["active", "rejected"]


@router.put("/accounts/{account_id}/approval")
def review_teacher(account_id: int, payload: AccountDecision, db: Session = Depends(get_db),
                   user: CurrentUser = Depends(require_admin)):
    """Serialize decisions so a teacher registration is reviewed only once."""
    account = db.scalar(select(UserAccount).where(UserAccount.id == account_id).with_for_update())
    if account is None:
        raise HTTPException(404, "Account not found")
    if account.role != "teacher" or account.status != "pending":
        raise HTTPException(409, "Only pending teacher registrations can be reviewed")
    account.status = payload.status
    account.reviewed_by = user.username
    account.reviewed_at = now_local()
    db.commit()
    return {"id": account.id, "status": account.status}
