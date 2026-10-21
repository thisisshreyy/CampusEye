"""Signed, expiring identities backed by provisioned accounts and role checks."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException
from sqlalchemy import select

from ai.config import AUTH_TOKEN_TTL_SECONDS


@dataclass(frozen=True)
class CurrentUser:
    role: str
    username: str = "Admin"
    student_id: int | None = None

    @classmethod
    def authenticate(cls, username: str, password: str) -> CurrentUser | None:
        username = username.strip()
        expected_username = os.getenv("ADMIN_USERNAME", "admin")
        if username == expected_username:
            expected_password = os.getenv("ADMIN_PASSWORD", "")
            if expected_password and hmac.compare_digest(password.encode(), expected_password.encode()):
                return cls("admin", username)
        from backend.core.database import SessionLocal
        from backend.models.academic import UserAccount

        with SessionLocal() as db:
            account = db.scalar(select(UserAccount).where(UserAccount.username == username))
            if account and verify_password(password, account.password_hash):
                if account.status != "active":
                    raise HTTPException(403, "Teacher registration is awaiting administrator approval" if account.status == "pending" else "Account access has been rejected. Contact an administrator.")
                return cls(account.role, account.username, account.student_id)
        return None


def hash_password(password: str) -> str:
    """Store a salted PBKDF2 digest, never a recoverable account password."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000).hex()
    return f"{salt}:{digest}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        salt, digest = encoded.split(":", 1)
    except (ValueError, AttributeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000).hex()
    return hmac.compare_digest(actual, digest)


def _token_secret():
    return os.getenv("AUTH_TOKEN_SECRET") or os.getenv("ADMIN_API_TOKEN")


def create_access_token(user: CurrentUser) -> str:
    secret = _token_secret()
    if not secret:
        raise HTTPException(503, "Authentication is not configured")
    payload = (
        json.dumps(
            {
                "username": user.username,
                "role": user.role,
                "student_id": user.student_id,
                "issued": int(time.time()),
                "nonce": secrets.token_hex(16),
            },
            separators=(",", ":"),
        )
        .encode()
        .hex()
    )
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"ce3.{payload}.{signature}"


def validate_access_token(authorization: str | None) -> CurrentUser | None:
    secret = _token_secret()
    if not secret or not isinstance(authorization, str):
        return None
    try:
        scheme, token = authorization.split()
        version, payload, signature = token.split(".")
        if scheme.lower() != "bearer" or version != "ce3" or len(token) > 4096:
            return None
        expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        data = json.loads(bytes.fromhex(payload))
        now = int(time.time())
        if not 0 < data["issued"] <= now + 60 or now - data["issued"] > AUTH_TOKEN_TTL_SECONDS:
            return None
        user = CurrentUser(data["role"], data["username"], data["student_id"])
        # Reject unknown roles before any route can treat them as privileged.
        if user.role not in {"admin", "teacher", "student"}:
            return None
        if user.role == "admin" and os.getenv("ADMIN_PASSWORD") and user.username == os.getenv("ADMIN_USERNAME", "admin"):
            return user
        # Resolve current privileges on every request so deletion or role changes
        # revoke access without waiting for the signed token to expire.
        from backend.core.database import SessionLocal
        from backend.models.academic import UserAccount

        with SessionLocal() as db:
            account = db.scalar(select(UserAccount).where(UserAccount.username == user.username))
            if account and account.status == "active" and account.role == user.role and account.student_id == user.student_id:
                return user
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    return None


def require_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    user = validate_access_token(authorization)
    if user is None:
        raise HTTPException(401, "Authentication required")
    return user


def require_staff(authorization: str | None = Header(default=None)) -> CurrentUser:
    user = require_user(authorization)
    if user.role not in {"admin", "teacher"}:
        raise HTTPException(403, "Staff access required")
    return user


def require_admin(
    x_admin_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> CurrentUser:
    user = validate_access_token(authorization)
    if user and user.role == "admin":
        return user
    expected = os.getenv("ADMIN_API_TOKEN")
    if expected and isinstance(x_admin_token, str) and hmac.compare_digest(x_admin_token.encode(), expected.encode()):
        return CurrentUser("admin", os.getenv("ADMIN_USERNAME", "admin"))
    raise HTTPException(403, "Administrator access required")
