"""CampusEye frame-to-face vision pipeline."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ai.config import FACE_DETECTION_CONFIDENCE, MIN_FACE_SIZE
from ai.validation.detection_quality import FaceDetectionQualityGate
from ai.vision.tracker import IoUTracker


@dataclass(frozen=True)
class VisionFace:
    """A face observed in one processed frame."""

    bbox: np.ndarray
    detection_score: float
    track_id: int
    embedding: np.ndarray


@dataclass(frozen=True)
class VisionFrame:
    """Deterministic output of one Vision Engine processing step."""

    faces: tuple[VisionFace, ...]


class VisionEngine:
    """Orchestrate tiled detection, filtering, tracking, and embeddings.

    Recognition and attendance are deliberately downstream stages. This keeps
    camera/frame processing independent from database state and allows the
    detector/tracker pipeline to be benchmarked without marking attendance.
    """

    def __init__(
        self,
        detector,
        encoder,
        tracker: IoUTracker | None = None,
        min_face_size: int = MIN_FACE_SIZE,
        min_detection_confidence: float = FACE_DETECTION_CONFIDENCE,
    ):
        if min_face_size < 1:
            raise ValueError("min_face_size must be positive")
        self.detector = detector
        self.encoder = encoder
        self.tracker = tracker or IoUTracker()
        self.min_face_size = min_face_size
        self.quality_gate = FaceDetectionQualityGate(min_detection_confidence, min_face_size)

    @staticmethod
    def _validate_frame(frame) -> None:
        if frame is None:
            raise ValueError("Frame is None")
        if not isinstance(frame, np.ndarray):
            raise TypeError("Frame must be a NumPy array")
        if frame.ndim != 3 or frame.shape[2] != 3:
            raise ValueError("Frame must be a BGR image with three channels")
        if frame.shape[0] == 0 or frame.shape[1] == 0:
            raise ValueError("Frame must not be empty")

    def _valid_faces(self, frame, faces):
        height, width = frame.shape[:2]
        valid = []

        for face in faces:
            bbox = np.asarray(face.bbox, dtype=np.float32)
            if bbox.shape != (4,) or not np.all(np.isfinite(bbox)):
                continue

            x1, y1, x2, y2 = bbox
            x1 = float(np.clip(x1, 0, width))
            y1 = float(np.clip(y1, 0, height))
            x2 = float(np.clip(x2, 0, width))
            y2 = float(np.clip(y2, 0, height))

            if x2 <= x1 or y2 <= y1:
                continue
            if min(x2 - x1, y2 - y1) < self.min_face_size:
                continue

            sanitized = np.asarray([x1, y1, x2, y2], dtype=np.float32)
            valid.append((face, sanitized))

        return valid

    def _assign_tracks(self, faces):
        tracks = self.tracker.update([box for _, box in faces])
        return [
            (track.detection_index, track.track_id)
            for track in tracks
            if track.detection_index is not None
        ]

    def process_frame(self, frame) -> VisionFrame:
        self._validate_frame(frame)
        detected = self.detector.detect(frame)
        detected = self.quality_gate.filter(detected, frame.shape)
        valid_faces = self._valid_faces(frame, detected)
        assignments = self._assign_tracks(valid_faces)

        embeddings = self.encoder.encode_batch(
            [valid_faces[index][0] for index, _ in assignments],
            frame,
        )

        results = []
        for embedding, (index, track_id) in zip(embeddings, assignments):
            results.append(
                VisionFace(
                    bbox=valid_faces[index][1].copy(),
                    detection_score=float(getattr(valid_faces[index][0], "det_score", 0.0)),
                    track_id=track_id,
                    embedding=np.asarray(embedding, dtype=np.float32),
                )
            )

        results.sort(key=lambda item: item.track_id)
        return VisionFrame(faces=tuple(results))
