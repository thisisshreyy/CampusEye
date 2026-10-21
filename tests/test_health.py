from fastapi import HTTPException

from backend.main import app, health_check, mark_attendance, readiness_check, root
from backend.schemas import AttendanceMarkRequest


class HealthySession:
    def __init__(self):
        self.executed = False

    def execute(self, statement):
        self.executed = True
        return 1


class BrokenSession:
    def execute(self, statement):
        raise RuntimeError("database offline")


def test_root_reports_api_version():
    response = root()
    assert response["message"] == "CampusEye API is running"
    assert "version" in response


def test_liveness_health_is_independent_of_database():
    assert health_check() == {"status": "healthy"}


def test_readiness_checks_database(monkeypatch):
    monkeypatch.setattr(app.state, "ai_ready", True, raising=False)
    db = HealthySession()
    assert readiness_check(db) == {"status": "ready", "database": "ready", "ai": "ready"}
    assert db.executed is True


def test_mark_attendance_rejects_unknown_classroom_before_recognition():
    class MissingClassroomSession:
        def get(self, model, classroom_id):
            return None

    request = AttendanceMarkRequest(embedding=[0.1, 0.2], classroom_id=2_147_483_647)

    try:
        mark_attendance(request, MissingClassroomSession())
    except HTTPException as exc:
        assert exc.status_code == 404
        assert exc.detail == "Classroom not found"
    else:
        raise AssertionError("unknown classrooms must be rejected")


def test_readiness_returns_service_unavailable_when_database_fails():
    try:
        readiness_check(BrokenSession())
    except HTTPException as exc:
        assert exc.status_code == 503
        assert exc.detail == "Database is not ready"
    else:
        raise AssertionError("readiness_check should fail when the database is unavailable")
