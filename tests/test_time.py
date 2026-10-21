from datetime import date, datetime

import pytest

from backend.core.time import now_local, today_local


def test_campus_timezone_is_configurable(monkeypatch):
    monkeypatch.setenv("CAMPUS_TIMEZONE", "UTC")
    assert now_local().tzinfo is None
    assert isinstance(now_local(), datetime)
    assert isinstance(today_local(), date)


def test_invalid_campus_timezone_is_rejected(monkeypatch):
    monkeypatch.setenv("CAMPUS_TIMEZONE", "Not/AZone")
    with pytest.raises(RuntimeError, match="Invalid CAMPUS_TIMEZONE"):
        now_local()
