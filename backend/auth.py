from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException

from ai.config import AUTH_TOKEN_TTL_SECONDS


@dataclass(frozen=True)
class CurrentUser:
    role: str
    username: str = "Admin"

    @classmethod
    def authenticate(cls, username: str, password: str) -> CurrentUser | None:
        expected_username = os.getenv("ADMIN_USERNAME")
        expected_password = os.getenv("ADMIN_PASSWORD")

        if not expected_username or not expected_password:
            return None

        username_ok = hmac.compare_digest(username.strip(), expected_username)
        password_ok = hmac.compare_digest(password, expected_password)
        if not (username_ok and password_ok):
            return None

        return cls(role="admin", username=username.strip())


def _token_secret() -> str | None:
    return os.getenv("AUTH_TOKEN_SECRET") or os.getenv("ADMIN_API_TOKEN")


def create_access_token(user: CurrentUser) -> str:
    """Create a signed bearer token with a bounded lifetime."""
    secret = _token_secret()
    if not secret:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured. Set AUTH_TOKEN_SECRET in the environment.",
        )

    role = user.role.encode("utf-8").hex()
    nonce = secrets.token_hex(16)
    issued_at = str(int(time.time()))
    payload = f"{role}.{nonce}.{issued_at}"
    signature = hmac.new(
        secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"ce2.{payload}.{signature}"


def validate_access_token(authorization: str | None) -> CurrentUser | None:
    """Validate a CampusEye bearer token and return its current user role."""
    secret = _token_secret()
    if not secret or not isinstance(authorization, str) or not authorization:
        return None

    parts = authorization.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None

    token_parts = parts[1].split(".")
    if len(token_parts) != 5 or token_parts[0] != "ce2":
        return None

    _, role_hex, nonce, issued_at, signature = token_parts
    try:
        issued = int(issued_at)
    except ValueError:
        return None
    now = int(time.time())
    if issued <= 0 or issued > now + 60 or now - issued > AUTH_TOKEN_TTL_SECONDS:
        return None

    payload = f"{role_hex}.{nonce}.{issued_at}"
    expected_signature = hmac.new(
        secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, expected_signature):
        return None

    try:
        role = bytes.fromhex(role_hex).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None

    if role != "admin":
        return None

    return CurrentUser(role=role, username=os.getenv("ADMIN_USERNAME") or "Admin")


def require_admin(
    x_admin_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> CurrentUser:
    """Accept the legacy admin token or the authenticated bearer token."""
    if not isinstance(authorization, str):
        authorization = None
    if not isinstance(x_admin_token, str):
        x_admin_token = None

    if authorization and validate_access_token(authorization) is not None:
        return CurrentUser(role="admin", username=os.getenv("ADMIN_USERNAME") or "Admin")

    expected = os.getenv("ADMIN_API_TOKEN")
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin API is not configured. Set ADMIN_API_TOKEN in the environment.",
        )

    if x_admin_token != expected:
        raise HTTPException(status_code=401, detail="Invalid admin token")

    return CurrentUser(role="admin", username=os.getenv("ADMIN_USERNAME") or "Admin")
