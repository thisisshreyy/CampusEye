"""Safe face crop and geometric preprocessing primitives."""

from __future__ import annotations

import numpy as np


def crop_face(frame: np.ndarray, bbox) -> np.ndarray:
    """Return a clipped BGR face crop; reject malformed or empty regions."""
    if frame is None or not isinstance(frame, np.ndarray):
        raise ValueError("Frame must be a NumPy array")
    if frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("Frame must be a BGR image with three channels")

    box = np.asarray(bbox, dtype=np.float32)
    if box.shape != (4,) or not np.all(np.isfinite(box)):
        raise ValueError("Face bounding box must contain four finite coordinates")

    height, width = frame.shape[:2]
    x1, y1, x2, y2 = box
    left = max(0, min(width, int(np.floor(x1))))
    top = max(0, min(height, int(np.floor(y1))))
    right = max(0, min(width, int(np.ceil(x2))))
    bottom = max(0, min(height, int(np.ceil(y2))))

    if right <= left or bottom <= top:
        raise ValueError("Face bounding box does not intersect the frame")

    crop = frame[top:bottom, left:right]
    if crop.size == 0:
        raise ValueError("Face crop is empty")
    return crop.copy()
