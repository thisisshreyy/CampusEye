"""Timed browser-camera lectures using the same attendance policy as CCTV."""

from dataclasses import dataclass, field
import logging
import threading

from sqlalchemy import select

from ai.vision.engine import VisionEngine
from ai.vision.temporal import TemporalConfirmation
from backend.core.database import SessionLocal
from backend.core.time import now_local
from backend.models import ClassSession, RecognitionEvent, SessionParticipant, Student
from backend.services.attendance_service import finalize_session_attendance, mark_attendance

logger = logging.getLogger(__name__)
FRAME_GAP_SECONDS = 30


@dataclass
class DeviceCapture:
    """Keep tracking state private to one browser lecture and serialize its frames."""

    vision: VisionEngine
    # Confirmation horizon matches IoUTracker.max_missing_frames so that a
    # detector dropout window the tracker already tolerates does not restart
    # the temporal evidence that marks a student present.
    temporal: TemporalConfirmation = field(default_factory=lambda: TemporalConfirmation(min_observations=1, max_frame_gap=5))
    lock: threading.RLock = field(default_factory=threading.RLock)
    event_count: int = 0
    frame_count: int = 0
    interrupted: bool = False
    identities: dict = field(default_factory=dict)


class DeviceLectureService:
    """Process uploaded frames and close lectures even when browser timers pause.

    A complete capture requires at least three processed frames and no long
    frame gaps. Losing the browser or camera preserves recognized presence but
    does not manufacture absences from missing coverage.
    """

    def __init__(self, detector, encoder, recognition_service, inference_lock):
        self.detector = detector
        self.encoder = encoder
        self.recognition_service = recognition_service
        self.inference_lock = inference_lock
        self._captures = {}
        self._lock = threading.RLock()
        self._shutdown = threading.Event()
        self._monitor = None

    def register(self, session_id):
        with self._lock:
            if len(self._captures) >= 4:
                raise ValueError("At most four browser lectures can run at once")
            self._captures[session_id] = DeviceCapture(VisionEngine(self.detector, self.encoder))

    def start_monitor(self):
        self._monitor = threading.Thread(target=self._watch, daemon=True, name="campuseye-device-deadlines")
        self._monitor.start()

    def _capture(self, session_id):
        with self._lock:
            return self._captures.get(session_id)

    def process_frame(self, session_id, image):
        """Confirm stable identities and commit only matches in the lecture roster."""
        capture = self._capture(session_id)
        if capture is None:
            raise ValueError("This lecture is no longer accepting camera frames")
        with capture.lock, SessionLocal() as db:
            session = db.scalar(select(ClassSession).where(ClassSession.id == session_id).with_for_update())
            if session is None or session.status != "running" or session.source != "device":
                raise ValueError("This lecture is no longer running")
            now = now_local()
            if now >= session.scheduled_end_at:
                self._finish_locked(db, session, capture)
                return {"session_id": session_id, "status": session.status, "results": []}
            if session.last_frame_at and (now - session.last_frame_at).total_seconds() > FRAME_GAP_SECONDS:
                capture.interrupted = True
            with self.inference_lock:
                output = capture.vision.process_frame(image)
            active = capture.vision.tracker.active_ids()
            capture.temporal.prune(active)
            capture.identities = {key: value for key, value in capture.identities.items() if key in active}
            roster = set(db.scalars(select(SessionParticipant.student_id).where(SessionParticipant.session_id == session_id)))
            results = []
            recognized_tracks = {}
            detected_faces = []
            face_matches = []
            matched_sids = set()
            for face in output.faces:
                sid, score = self.recognition_service.match(face.embedding)
                face_matches.append((face, sid, score))
                if sid is not None:
                    matched_sids.add(sid)

            student_map = {}
            if matched_sids:
                students = db.scalars(select(Student).where(Student.id.in_(matched_sids))).all()
                student_map = {s.id: s for s in students}

            for face, student_id, score in face_matches:
                student = student_map.get(student_id) if student_id else None
                in_roster = student_id is not None and (student_id in roster or len(roster) == 0)
                is_recognized = student is not None and in_roster

                detected_faces.append({
                    "bbox": [float(c) for c in face.bbox],
                    "score": float(face.detection_score),
                    "track_id": int(face.track_id),
                    "student_id": int(student.id) if student else None,
                    "name": student.name if student else None,
                    "roll_no": student.roll_no if student else None,
                    "recognized": bool(is_recognized),
                })

                if not capture.temporal.observe(face.track_id, face.embedding, capture.frame_count):
                    continue
                if face.track_id in capture.identities:
                    continue
                if not is_recognized:
                    continue
                _, created = mark_attendance(db, student_id, session.classroom_id, session_id, commit=False)
                if capture.event_count < 5000:
                    db.add(RecognitionEvent(session_id=session_id, student_id=student_id, track_id=face.track_id,
                                            score=float(score), confirmed=True,
                                            message="Automatically marked present from browser lecture camera"))
                    capture.event_count += 1
                recognized_tracks[face.track_id] = student_id
                results.append({"student_id": student_id, "name": student.name, "roll_no": student.roll_no,
                                "recognized": True, "attendance_marked": created, "score": float(score)})
            session.last_frame_at = now
            db.commit()
            capture.frame_count += 1
            capture.identities.update(recognized_tracks)
            return {
                "session_id": session_id,
                "status": session.status,
                "results": results,
                "detected_faces": detected_faces,
                "face_count": len(detected_faces),
            }

    def _finish_locked(self, db, session, capture, *, interrupted=False):
        now = now_local()
        healthy = (not interrupted and not capture.interrupted and capture.frame_count >= 1
                   and session.last_frame_at is not None
                   and (now - session.last_frame_at).total_seconds() <= FRAME_GAP_SECONDS)
        if healthy:
            finalize_session_attendance(db, session.id)
        session.status = "completed" if healthy else "incomplete"
        session.ended_at = now
        db.commit()
        with self._lock:
            self._captures.pop(session.id, None)

    def finish(self, session_id, *, interrupted=False):
        capture = self._capture(session_id)
        lock = capture.lock if capture else threading.RLock()
        with lock, SessionLocal() as db:
            session = db.scalar(select(ClassSession).where(ClassSession.id == session_id).with_for_update())
            if session and session.source == "device" and session.status == "running":
                if capture is None:
                    capture = DeviceCapture(VisionEngine(self.detector, self.encoder))
                self._finish_locked(db, session, capture, interrupted=interrupted)

    def expire_due(self):
        """Enforce persisted deadlines and detect disconnected browser captures."""
        now = now_local()
        with SessionLocal() as db:
            running = list(db.scalars(select(ClassSession).where(ClassSession.source == "device", ClassSession.status == "running")))
            due = [(row.id, now < row.scheduled_end_at) for row in running
                   if now >= row.scheduled_end_at or (now - (row.last_frame_at or row.started_at)).total_seconds() > FRAME_GAP_SECONDS]
        for session_id, disconnected in due:
            self.finish(session_id, interrupted=disconnected)

    def _watch(self):
        while not self._shutdown.wait(1):
            try:
                self.expire_due()
            except Exception:
                logger.exception("Could not check browser lecture deadlines")

    def shutdown(self):
        self._shutdown.set()
        if self._monitor:
            self._monitor.join(timeout=5)
        with self._lock:
            ids = list(self._captures)
        for session_id in ids:
            self.finish(session_id, interrupted=True)
