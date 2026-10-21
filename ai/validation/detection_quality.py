"""Frame-level face quality checks used by the multi-face Vision Engine."""

from __future__ import annotations

import numpy as np

from ai.config import FACE_DETECTION_CONFIDENCE, MIN_FACE_SIZE


class FaceDetectionQualityGate:
    """Filter detections without enforcing single-face enrollment semantics."""

    def __init__(
        self,
        min_confidence: float = FACE_DETECTION_CONFIDENCE,
        min_face_size: int = MIN_FACE_SIZE,
    ):
        if not 0.0 <= min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0 and 1")
        if min_face_size < 1:
            raise ValueError("min_face_size must be positive")
        self.min_confidence = min_confidence
        self.min_face_size = min_face_size

    def accept(self, face, frame_shape) -> bool:
        height, width = frame_shape[:2]
        confidence = float(getattr(face, "det_score", 0.0))
        if not np.isfinite(confidence) or confidence < self.min_confidence:
            return False

        bbox = np.asarray(getattr(face, "bbox", []), dtype=np.float32)
        if bbox.shape != (4,) or not np.all(np.isfinite(bbox)):
            return False

        x1, y1, x2, y2 = bbox
        x1, y1 = max(0.0, x1), max(0.0, y1)
        x2, y2 = min(float(width), x2), min(float(height), y2)
        return x2 > x1 and y2 > y1 and min(x2 - x1, y2 - y1) >= self.min_face_size

    def filter(self, faces, frame_shape):
        return [face for face in faces if self.accept(face, frame_shape)]
