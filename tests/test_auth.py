import pytest
from fastapi import HTTPException

from backend.auth import (
    create_access_token,
    require_admin,
    validate_access_token,
)


def test_admin_token_is_required(monkeypatch):
    monkeypatch.setenv("ADMIN_API_TOKEN", "secret")

    assert require_admin("secret").role == "admin"

    with pytest.raises(HTTPException) as exc_info:
        require_admin("wrong")

    assert exc_info.value.status_code == 403


def test_missing_legacy_token_requires_an_admin_identity(monkeypatch, admin_user):
    monkeypatch.delenv("ADMIN_API_TOKEN", raising=False)

    with pytest.raises(HTTPException) as exc_info:
        require_admin(None)

    assert exc_info.value.status_code == 403

    monkeypatch.setenv("AUTH_TOKEN_SECRET", "test-secret")
    token = create_access_token(admin_user)
    assert require_admin(authorization=f"Bearer {token}") == admin_user


def test_access_token_round_trip(monkeypatch, admin_user):
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "test-secret")
    user = admin_user

    token = create_access_token(user)

    assert validate_access_token(f"Bearer {token}").role == "admin"


def test_access_token_rejects_tampering(monkeypatch, admin_user):
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "test-secret")
    token = create_access_token(admin_user)
    tampered = token[:-1] + ("0" if token[-1] != "0" else "1")

    assert validate_access_token(f"Bearer {tampered}") is None


def test_access_token_expiry(monkeypatch, admin_user):
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "test-secret")
    monkeypatch.setattr("backend.auth.time.time", lambda: 1_000)
    token = create_access_token(admin_user)
    monkeypatch.setattr("backend.auth.time.time", lambda: 1_000 + 28_801)
    assert validate_access_token(f"Bearer {token}") is None
