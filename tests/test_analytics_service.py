from datetime import date, timedelta

from backend.services.analytics_service import _required_classes, _risk, _current_streak


def test_risk_levels():
    assert _risk(90) == "low"
    assert _risk(80) == "medium"
    assert _risk(70) == "high"


def test_required_classes():
    assert _required_classes(9, 10, 0.75) == 0
    assert _required_classes(5, 10, 0.75) == 10


def test_current_streak():
    today = date.today()
    dates = {today, today - timedelta(days=1), today - timedelta(days=2)}
    assert _current_streak(dates, today) == 3
