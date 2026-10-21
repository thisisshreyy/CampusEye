import hashlib
import hmac
import time

from backend.auth import CurrentUser, create_access_token, validate_access_token


def test_malformed_utf8_role_hex_is_rejected(monkeypatch):
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "s" * 32)
    issued = str(int(time.time()))
    role_hex = "ff"
    nonce = "0" * 32
    payload = f"{role_hex}.{nonce}.{issued}"
    signature = hmac.new(
        b"s" * 32, payload.encode(), hashlib.sha256
    ).hexdigest()
    token = f"ce2.{payload}.{signature}"

    assert validate_access_token(f"Bearer {token}") is None


def test_created_access_token_round_trips(monkeypatch):
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "s" * 32)
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    token = create_access_token(CurrentUser(role="admin"))
    assert validate_access_token(f"Bearer {token}") == CurrentUser(role="admin")
