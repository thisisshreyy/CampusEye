from __future__ import annotations

import os
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _zone() -> ZoneInfo:
    name = os.getenv("CAMPUS_TIMEZONE", "Asia/Kolkata").strip()
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(f"Invalid CAMPUS_TIMEZONE: {name}") from exc


def now_local() -> datetime:
    return datetime.now(_zone()).replace(tzinfo=None)


def today_local() -> date:
    return now_local().date()
