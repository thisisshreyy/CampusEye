from types import SimpleNamespace

import pytest

from ai.validation.detection_quality import FaceDetectionQualityGate


def face(score=0.9, bbox=(10, 10, 110, 110)):
    return SimpleNamespace(det_score=score, bbox=bbox)


def test_accepts_multiple_independent_good_faces():
    gate = FaceDetectionQualityGate(min_confidence=0.5, min_face_size=50)
    result = gate.filter([face(), face(bbox=(200, 20, 300, 120))], (240, 320, 3))
    assert len(result) == 2


def test_rejects_low_confidence_and_small_faces():
    gate = FaceDetectionQualityGate(min_confidence=0.5, min_face_size=50)
    result = gate.filter([face(score=0.4), face(bbox=(10, 10, 40, 40))], (240, 320, 3))
    assert result == []


def test_rejects_invalid_detection_values():
    gate = FaceDetectionQualityGate()
    assert not gate.accept(face(score=float("nan")), (240, 320, 3))


def test_rejects_invalid_configuration():
    with pytest.raises(ValueError):
        FaceDetectionQualityGate(min_confidence=1.1)
    with pytest.raises(ValueError):
        FaceDetectionQualityGate(min_face_size=0)
