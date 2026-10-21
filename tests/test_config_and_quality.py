import numpy as np
import pytest

from ai.validation.quality import FaceQualityValidator


class DummyFace:
    def __init__(self, det_score=0.9, bbox=(10, 10, 120, 120)):
        self.det_score = det_score
        self.bbox = np.array(bbox, dtype=np.float32)


def test_quality_accepts_single_good_face():
    valid, message = FaceQualityValidator(min_confidence=0.5, min_face_size=80).validate(
        [DummyFace()]
    )
    assert valid is True
    assert message == "Face quality is acceptable"


def test_quality_rejects_multiple_faces():
    valid, message = FaceQualityValidator().validate([DummyFace(), DummyFace()])
    assert valid is False
    assert "Multiple faces" in message


def test_quality_rejects_small_face():
    valid, message = FaceQualityValidator(min_face_size=100).validate(
        [DummyFace(bbox=(0, 0, 50, 60))]
    )
    assert valid is False
    assert message == "Face is too small"


def test_runtime_config_parsers_validate_values():
    from ai.config import _float_env, _int_env

    assert _float_env("TEST_FLOAT", 0.5, 0.0, 1.0) == 0.5
    assert _int_env("TEST_INT", 10, 1, 100) == 10


def test_runtime_config_parsers_reject_invalid_values(monkeypatch):
    from ai.config import _float_env, _int_env

    monkeypatch.setenv("TEST_FLOAT", "not-a-number")
    monkeypatch.setenv("TEST_INT", "not-an-integer")

    with pytest.raises(RuntimeError):
        _float_env("TEST_FLOAT", 0.5, 0.0, 1.0)

    with pytest.raises(RuntimeError):
        _int_env("TEST_INT", 10, 1, 100)
