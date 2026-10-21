from __future__ import annotations

import logging
import threading
import time

import cv2
from sqlalchemy import select

from ai.capture.opencv import RTSPCamera
from ai.config import (
    VISION_DETECTION_INTERVAL_MS,
    CCTV_MAX_DISCONNECT_SECONDS,
    VISION_TILE_HEIGHT,
    VISION_TILE_OVERLAP_PERCENT,
    VISION_TILE_WIDTH,
)
from ai.detection.tiled_detector import TiledFaceDetector
from ai.vision.engine import VisionEngine
from ai.vision.temporal import TemporalConfirmation
from backend.core.database import SessionLocal
from backend.core.time import now_local
from backend.models import ClassSession, RecognitionEvent, SessionParticipant
from backend.services.attendance_service import finalize_session_attendance, mark_attendance

logger = logging.getLogger("campuseye.cctv")


class CCTVService:
    """Manage isolated RTSP workers for active class sessions."""

    def __init__(self, detector, encoder, recognition_service):
        self.detector = detector
        self.encoder = encoder
        self.recognition_service = recognition_service
        self._workers = {}
        self._latest_jpegs: dict[int, bytes] = {}
        self._lock = threading.RLock()
        # The same InsightFace/ONNX model objects are shared among sessions.
        self._inference_lock = threading.Lock()

    def start(self, session_id: int, camera_url: str):
        with self._lock:
            if len(self._workers) >= 4:
                raise RuntimeError("At most four camera workers may run in one API process")
            if session_id in self._workers:
                raise RuntimeError("Session camera is already running")
            stop = threading.Event()
            finalize_requested = threading.Event()
            ready = threading.Event()
            error = []
            thread = threading.Thread(
                target=self._run,
                args=(session_id, camera_url, stop, finalize_requested, ready, error),
                daemon=True,
                name=f"campuseye-cctv-{session_id}",
            )
            self._workers[session_id] = (thread, stop, finalize_requested)
            thread.start()
        if not ready.wait(timeout=8):
            self.stop(session_id, finalize=False)
            raise RuntimeError("CCTV worker did not initialize in time")
        if error:
            self.stop(session_id, finalize=False)
            raise RuntimeError(error[0])

    def stop(self, session_id: int, *, finalize: bool = True):
        with self._lock:
            worker = self._workers.get(session_id)
        if worker:
            if finalize:
                worker[2].set()
            worker[1].set()
            worker[0].join(timeout=10)
            if worker[0].is_alive():
                raise RuntimeError("CCTV worker did not stop within the shutdown timeout")
        with self._lock:
            current = self._workers.get(session_id)
            if current is worker:
                self._workers.pop(session_id, None)

    def status(self, session_id: int) -> bool:
        with self._lock:
            worker = self._workers.get(session_id)
            return bool(worker and worker[0].is_alive())

    def latest_jpeg(self, session_id: int) -> bytes | None:
        with self._lock:
            return self._latest_jpegs.get(session_id)

    def stop_all(self):
        for session_id in list(self._workers):
            try:
                self.stop(session_id, finalize=False)
            except RuntimeError:
                logger.exception("Failed to stop CCTV worker for session %s", session_id)

    def _run(
        self,
        session_id: int,
        camera_url: str,
        stop: threading.Event,
        finalize_requested: threading.Event,
        ready: threading.Event,
        error: list,
    ):
        camera = None
        failed = False
        received_frame = False
        interrupted = False
        try:
            # Snapshot the explicit roster. Never mark a globally registered student
            # present in an unrelated classroom session.
            with SessionLocal() as db:
                expected_ids = set(db.scalars(
                    select(SessionParticipant.student_id).where(
                        SessionParticipant.session_id == session_id
                    )
                ).all())
                if not expected_ids:
                    raise RuntimeError("CCTV session cannot run with an empty roster")

            camera = RTSPCamera(camera_url, reconnect_attempts=0)
            tiled_detector = TiledFaceDetector(
                self.detector,
                tile_width=VISION_TILE_WIDTH,
                tile_height=VISION_TILE_HEIGHT,
                overlap=VISION_TILE_OVERLAP_PERCENT / 100.0,
            )
            vision = VisionEngine(tiled_detector, self.encoder)
            temporal = TemporalConfirmation()
            frame_index = 0
            event_count = 0
            # Bound forgotten sessions and event growth from repeated track churn.
            deadline = time.monotonic() + 8 * 60 * 60
            next_detection = 0.0
            track_identities: dict[int, int] = {}
            unknown_tracks: set[int] = set()
            read_errors = 0
            disconnected_since = None
            interval_seconds = VISION_DETECTION_INTERVAL_MS / 1000.0

            while not stop.is_set():
                if time.monotonic() >= deadline:
                    interrupted = True
                    break
                try:
                    frame = camera.read()
                    received_frame = True
                    read_errors = 0
                    disconnected_since = None
                    # Do not report successful startup before a real frame exists.
                    ready.set()
                    ok, encoded = cv2.imencode(
                        ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 78]
                    )
                    if ok:
                        with self._lock:
                            self._latest_jpegs[session_id] = encoded.tobytes()
                except RuntimeError:
                    interrupted = True
                    read_errors += 1
                    if disconnected_since is None:
                        disconnected_since = time.monotonic()
                    with self._lock:
                        self._latest_jpegs.pop(session_id, None)
                    if time.monotonic() - disconnected_since >= CCTV_MAX_DISCONNECT_SECONDS:
                        raise RuntimeError("CCTV reconnect deadline exceeded")
                    logger.warning("CCTV read failed for session %s, attempt %s", session_id, read_errors)
                    if stop.wait(min(5.0, 0.5 * read_errors)):
                        break
                    try:
                        camera.release()
                        camera = RTSPCamera(camera_url, reconnect_attempts=0)
                    except Exception:  # noqa: BLE001
                        # Avoid printing credentials present in the RTSP URL.
                        logger.warning("CCTV reconnect attempt failed for session %s", session_id)
                    continue

                now = time.monotonic()
                if now < next_detection:
                    continue
                next_detection = now + interval_seconds
                # Protect shared model objects when multiple CCTV streams run.
                with self._inference_lock:
                    output = vision.process_frame(frame)

                active_tracks = vision.tracker.active_ids()
                temporal.prune(active_tracks)
                for track_id in tuple(track_identities):
                    if track_id not in active_tracks:
                        del track_identities[track_id]
                unknown_tracks.intersection_update(active_tracks)

                with SessionLocal() as db:
                    session = db.scalar(select(ClassSession).where(ClassSession.id == session_id).with_for_update())
                    if session is None or session.status != "running":
                        break
                    dirty = False
                    for face in output.faces:
                        if not temporal.observe(face.track_id, face.embedding, frame_index):
                            continue
                        student_id, score = self.recognition_service.match(face.embedding)
                        if student_id not in expected_ids:
                            student_id = None
                        previous_student_id = track_identities.get(face.track_id)
                        if previous_student_id is not None:
                            # A recognized face must not switch identities mid-track.
                            continue
                        if student_id is None and face.track_id in unknown_tracks:
                            continue
                        if student_id is not None:
                            track_identities[face.track_id] = student_id
                            unknown_tracks.discard(face.track_id)
                            # Temporal confirmation and roster membership are
                            # required before recognition can grant attendance.
                            mark_attendance(db, student_id, session.classroom_id, session_id, commit=False)
                            dirty = True
                        else:
                            unknown_tracks.add(face.track_id)
                        if event_count >= 5000:
                            continue
                        event_count += 1
                        db.add(RecognitionEvent(
                            session_id=session_id,
                            student_id=student_id,
                            track_id=face.track_id,
                            score=float(score),
                            confirmed=student_id is not None,
                            message="Automatically marked present after stable recognition" if student_id is not None else "Unknown, ambiguous or unassigned face",
                        ))
                        dirty = True
                    if dirty:
                        db.commit()
                frame_index += 1
        except Exception as exc:  # noqa: BLE001
            failed = True
            # Do not echo raw backend exceptions containing camera credentials.
            error.append("CCTV worker failed to acquire/process a stable camera stream")
            ready.set()
            logger.error("CCTV worker failed for session %s (%s)", session_id, type(exc).__name__)
        finally:
            ready.set()
            if camera is not None:
                camera.release()
            try:
                with SessionLocal() as db:
                    session = db.get(ClassSession, session_id)
                    if session is not None and session.status == "running":
                        # Only an explicitly ended, successfully captured lecture
                        # may assign absences. Failed/interrupted streams stay open
                        # for recovery rather than manufacturing absent students.
                        if failed or not received_frame or not stop.is_set():
                            session.status = "failed"
                        elif interrupted or not finalize_requested.is_set():
                            # Deployments, shutdowns, and timeouts are not a
                            # teacher's explicit end-of-class confirmation.
                            session.status = "incomplete"
                        else:
                            finalize_session_attendance(db, session_id)
                            session.status = "completed"
                        session.ended_at = now_local()
                        db.commit()
            except Exception:  # noqa: BLE001
                logger.error("Could not finalize CCTV session %s; marking failed", session_id)
                try:
                    with SessionLocal() as db:
                        session = db.get(ClassSession, session_id)
                        if session is not None and session.status == "running":
                            session.status = "failed"
                            session.ended_at = now_local()
                            db.commit()
                except Exception:  # noqa: BLE001
                    logger.error("Could not update failed CCTV session %s", session_id)
            finally:
                with self._lock:
                    self._workers.pop(session_id, None)
                    self._latest_jpegs.pop(session_id, None)
