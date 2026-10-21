"""Conservative image-quality checks for enrollment samples."""

from __future__ import annotations

import cv2
import numpy as np


def validate_enrollment_image(image) -> tuple[bool, str]:
    if image is None or not isinstance(image, np.ndarray):
        return False, "Invalid enrollment image"
    if image.ndim != 3 or image.shape[2] != 3:
        return False, "Enrollment image must be a color image"
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if not np.all(np.isfinite(gray)):
        return False, "Enrollment image contains invalid values"

    brightness = float(np.mean(gray))
    if brightness < 25 or brightness > 235:
        return False, "Enrollment image is too dark or too bright"

    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if sharpness < 20:
        return False, "Enrollment image is too blurry"

    return True, "Enrollment image quality is acceptable"
