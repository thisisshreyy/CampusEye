"""Shared persisted identities for tests of account-backed authentication."""

from uuid import uuid4

import pytest
from sqlalchemy import delete

from backend.auth import CurrentUser, hash_password
from backend.core.database import SessionLocal
from backend.models.academic import UserAccount


@pytest.fixture
def admin_user():
    """Provision an active admin so token checks exercise a valid identity.

    Token validation resolves current database privileges on every request.
    A signed token alone does not provision an account or grant a role.
    """
    username = f"test_admin_{uuid4().hex}"
    with SessionLocal() as db:
        db.add(UserAccount(username=username, role="admin", status="active",
                           password_hash=hash_password("disposable-admin-password")))
        db.commit()
    try:
        yield CurrentUser(role="admin", username=username)
    finally:
        with SessionLocal() as db:
            db.execute(delete(UserAccount).where(UserAccount.username == username))
            db.commit()
