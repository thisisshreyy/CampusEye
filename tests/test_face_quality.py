from types import SimpleNamespace

from ai.validation.quality import FaceQualityValidator


def make_face(confidence=0.9, width=120, height=120):
    return SimpleNamespace(
        det_score=confidence,
        bbox=[0, 0, width, height],
    )


def test_rejects_no_face():
    valid, message = FaceQualityValidator().validate([])
    assert not valid
    assert message == "No face detected"


def test_rejects_multiple_faces():
    faces = [make_face(), make_face()]
    valid, message = FaceQualityValidator().validate(faces)
    assert not valid
    assert message == "Multiple faces detected. Keep only one face in the frame"


def test_accepts_good_face():
    valid, message = FaceQualityValidator().validate([make_face()])
    assert valid
    assert message == "Face quality is acceptable"


def test_rejects_small_face():
    valid, message = FaceQualityValidator().validate([make_face(width=20, height=20)])
    assert not valid
    assert message == "Face is too small"
