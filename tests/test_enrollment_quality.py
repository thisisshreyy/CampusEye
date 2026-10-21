import cv2
import numpy as np

from ai.validation.enrollment_quality import validate_enrollment_image


def test_rejects_dark_image():
    image = np.zeros((200, 200, 3), dtype=np.uint8)
    ok, message = validate_enrollment_image(image)
    assert not ok
    assert "dark" in message


def test_accepts_textured_well_exposed_image():
    image = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(image, (40, 40), (280, 200), (180, 180, 180), -1)
    cv2.line(image, (40, 40), (280, 200), (40, 40, 40), 4)
    cv2.line(image, (280, 40), (40, 200), (40, 40, 40), 4)
    ok, message = validate_enrollment_image(image)
    assert ok, message
