"""Safety regressions for CCTV-first attendance behavior."""

import threading

import numpy as np
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from ai.vision.temporal import TemporalConfirmation
from ai.vision.tracker import IoUTracker
from backend.core.database import Base
from backend.models import Attendance, ClassSession, Classroom, SessionParticipant, Student
from backend.routes.sessions import SessionCreate, _redact_url
from backend.services.attendance_service import mark_attendance
import backend.services.cctv_service as cctv_module


def test_rtsp_credentials_and_query_are_not_returned():
    redacted = _redact_url("rtsp://alice:p4ss@192.0.2.20:554/live?token=secret#secret")
    assert redacted == "rtsp://192.0.2.20:554/[stream-redacted]"
    assert _redact_url("rtsp://192.0.2.20/live?auth=secret") == "rtsp://192.0.2.20/[stream-redacted]"


@pytest.mark.parametrize("students", [[], [1, 1], [-1], [0]])
def test_cctv_requires_valid_explicit_roster(students):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        SessionCreate(classroom_id=1, section_id=1, camera_id=1, student_ids=students)


def test_cctv_accepts_valid_roster():
    assert SessionCreate(classroom_id=1, section_id=1, camera_id=1, student_ids=[1, 3]).student_ids == [1, 3]


def test_mark_cannot_write_outside_cctv_roster():
    class NoRoster:
        def scalar(self, statement):
            return None
    with pytest.raises(ValueError, match="outside"):
        mark_attendance(NoRoster(), 777, classroom_id=1, session_id=9)


def test_track_evidence_is_pruned():
    tracker = IoUTracker()
    tracker.update([[0, 0, 100, 100]])
    assert tracker.active_ids() == {1}
    temporal = TemporalConfirmation()
    temporal.observe(1, [1., 0.], 0)
    temporal.prune(set())
    assert temporal._tracks == {}


def _db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/cctv_safety.sqlite")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    with sessions() as db:
        student = Student(roll_no="T100", name="Expected", department="ECE", year="3")
        classroom = Classroom(room_number="ROOM-01", lecture="Test", start_time="10:00", end_time="11:00")
        db.add_all([student, classroom])
        db.flush()
        session = ClassSession(classroom_id=classroom.id, status="running", camera_url="rtsp://dummy/live")
        db.add(session)
        db.flush()
        db.add(SessionParticipant(session_id=session.id, student_id=student.id))
        db.commit()
        return sessions, session.id


def test_initial_camera_failure_never_creates_absence(tmp_path, monkeypatch):
    sessions, session_id = _db(tmp_path)
    monkeypatch.setattr(cctv_module, "SessionLocal", sessions)

    class MissingCamera:
        def __init__(self, url, **_kwargs):
            raise RuntimeError("RTSP source unavailable")

    monkeypatch.setattr(cctv_module, "RTSPCamera", MissingCamera)
    service = cctv_module.CCTVService(object(), object(), object())
    stop, finalize, ready, error = threading.Event(), threading.Event(), threading.Event(), []
    service._run(session_id, "rtsp://dummy/live", stop, finalize, ready, error)
    assert ready.is_set() and error
    with sessions() as db:
        assert db.get(ClassSession, session_id).status == "failed"
        assert db.scalars(select(Attendance)).all() == []


def test_clean_stop_finalizes_expected_absence(tmp_path, monkeypatch):
    sessions, session_id = _db(tmp_path)
    monkeypatch.setattr(cctv_module, "SessionLocal", sessions)

    class FakeCamera:
        def __init__(self, url, **_kwargs):
            pass
        def read(self):
            return np.zeros((32, 32, 3), dtype=np.uint8)
        def release(self):
            pass

    class Detector:
        def detect(self, frame):
            return []

    class Encoder:
        def encode_batch(self, faces, frame):
            return []

    monkeypatch.setattr(cctv_module, "RTSPCamera", FakeCamera)
    service = cctv_module.CCTVService(Detector(), Encoder(), object())
    service.start(session_id, "rtsp://dummy/live")
    service.stop(session_id)
    with sessions() as db:
        assert db.get(ClassSession, session_id).status == "completed"
        records = db.scalars(select(Attendance)).all()
        assert len(records) == 1 and records[0].status == "absent"


def test_backend_shutdown_leaves_session_incomplete_without_absences(tmp_path, monkeypatch):
    sessions, session_id = _db(tmp_path)
    monkeypatch.setattr(cctv_module, "SessionLocal", sessions)

    class FakeCamera:
        def __init__(self, url, **_kwargs):
            pass
        def read(self):
            return np.zeros((32, 32, 3), dtype=np.uint8)
        def release(self):
            pass

    class Detector:
        def detect(self, frame):
            return []

    class Encoder:
        def encode_batch(self, faces, frame):
            return []

    monkeypatch.setattr(cctv_module, "RTSPCamera", FakeCamera)
    service = cctv_module.CCTVService(Detector(), Encoder(), object())
    service.start(session_id, "rtsp://dummy/live")
    service.stop_all()
    with sessions() as db:
        assert db.get(ClassSession, session_id).status == "incomplete"
        assert db.scalars(select(Attendance)).all() == []


def test_processing_exception_fails_session_without_absences(tmp_path, monkeypatch):
    sessions, session_id = _db(tmp_path)
    monkeypatch.setattr(cctv_module, "SessionLocal", sessions)

    class FakeCamera:
        def __init__(self, url, **_kwargs):
            pass
        def read(self):
            return np.zeros((32, 32, 3), dtype=np.uint8)
        def release(self):
            pass

    class BrokenDetector:
        def detect(self, frame):
            raise ValueError("simulated AI inference failure")

    monkeypatch.setattr(cctv_module, "RTSPCamera", FakeCamera)
    service = cctv_module.CCTVService(BrokenDetector(), object(), object())
    stop, finalize, ready = threading.Event(), threading.Event(), threading.Event()
    errors = []
    service._run(session_id, "rtsp://dummy/live", stop, finalize, ready, errors)
    assert ready.is_set() and errors
    with sessions() as db:
        assert db.get(ClassSession, session_id).status == "failed"
        assert db.scalars(select(Attendance)).all() == []
