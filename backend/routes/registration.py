"""Public signup and administrator review of teacher access."""

import hmac
import os
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, SecretStr, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, hash_password, require_admin
from backend.core.database import get_db
from backend.core.time import now_local
from backend.models import Student
from backend.models.academic import UserAccount

router = APIRouter(tags=["Registration"])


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


@router.post("/auth/register", status_code=201)
def register(payload: Registration, db: Session = Depends(get_db)):
    """Create credentials atomically with a new, unclaimed student profile.

    Signup cannot attach to an existing roll number: knowing a roll number does
    not prove identity or authorize access to its private attendance history.
    Existing profiles can be linked by an administrator through provisioning.
    """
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
        db.add(student)
    try:
        db.flush()
        account = UserAccount(username=payload.username, password_hash=hash_password(payload.password.get_secret_value()),
                              role=payload.role, status="pending" if payload.role == "teacher" else "active",
                              student_id=student.id if student else None)
        db.add(account)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Username or roll number is already registered") from exc
    return {"username": account.username, "role": account.role, "status": account.status,
            "message": "Registration submitted. An administrator must approve your teacher account before you can sign in." if account.status == "pending" else "Account created. You can now sign in."}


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
