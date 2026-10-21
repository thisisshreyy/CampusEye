import numpy as np
import pytest

from ai.vision.engine import VisionEngine


class FakeFace:
    def __init__(self, bbox, score=0.9):
        self.bbox = np.asarray(bbox, dtype=np.float32)
        self.det_score = score
        self.kps = np.asarray(
            [[30, 30], [70, 30], [50, 50], [35, 75], [65, 75]],
            dtype=np.float32,
        )


class FakeDetector:
    def __init__(self, faces):
        self.faces = faces

    def detect(self, _frame):
        return self.faces


class FakeEncoder:
    def encode_batch(self, faces, _frame):
        return [
            np.asarray([index + 1, index + 2], dtype=np.float32)
            / np.linalg.norm([index + 1, index + 2])
            for index, _ in enumerate(faces)
        ]


def make_engine(faces):
    return VisionEngine(FakeDetector(faces), FakeEncoder(), min_face_size=80)


def test_engine_filters_small_faces_and_returns_stable_track():
    face = FakeFace([10, 10, 110, 110])
    engine = make_engine([face])

    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    first = engine.process_frame(frame)
    second = engine.process_frame(frame)

    assert len(first.faces) == 1
    assert first.faces[0].track_id == second.faces[0].track_id
    np.testing.assert_allclose(
        first.faces[0].embedding,
        [1 / np.sqrt(5), 2 / np.sqrt(5)],
    )


def test_engine_rejects_invalid_frames():
    engine = make_engine([])

    with pytest.raises(ValueError, match="Frame is None"):
        engine.process_frame(None)

    with pytest.raises(ValueError, match="three channels"):
        engine.process_frame(np.zeros((10, 10), dtype=np.uint8))


def test_engine_filters_invalid_and_small_detections():
    faces = [
        FakeFace([0, 0, 10, 10]),
        FakeFace([20, 20, 30, 100]),
        FakeFace([40, 40, 160, 160]),
    ]
    result = make_engine(faces).process_frame(
        np.zeros((200, 200, 3), dtype=np.uint8)
    )

    assert len(result.faces) == 1
    np.testing.assert_allclose(result.faces[0].bbox, [40, 40, 160, 160])



def test_engine_preserves_many_faces_as_one_embedding_per_face():
    faces = [
        FakeFace(
            [
                (index % 10) * 90 + 5,
                (index // 10) * 90 + 5,
                (index % 10) * 90 + 85,
                (index // 10) * 90 + 85,
            ]
        )
        for index in range(100)
    ]
    engine = make_engine(faces)
    result = engine.process_frame(np.zeros((900, 1000, 3), dtype=np.uint8))

    assert len(result.faces) == 100
    assert len({face.track_id for face in result.faces}) == 100
    assert all(face.embedding.shape == (2,) for face in result.faces)


def test_engine_does_not_mutate_detector_bbox():
    face = FakeFace([-20, -20, 120, 120])
    engine = make_engine([face])

    result = engine.process_frame(np.zeros((100, 100, 3), dtype=np.uint8))

    np.testing.assert_allclose(face.bbox, [-20, -20, 120, 120])
    np.testing.assert_allclose(result.faces[0].bbox, [0, 0, 100, 100])
