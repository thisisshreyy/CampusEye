import numpy as np
import pytest

from ai.embeddings.encoder import FaceEncoder


class FakeRecognitionModel:
    input_size = (112, 112)
    taskname = "recognition"

    def prepare(self, _ctx_id):
        """Match model initialization without loading ONNX weights."""

    def get_feat(self, images):
        batch = images if isinstance(images, list) else [images]
        return np.asarray(
            [[float(index + 1), float(index + 2)] for index in range(len(batch))],
            dtype=np.float32,
        )


class FakeFace:
    def __init__(self, kps):
        self.kps = np.asarray(kps, dtype=np.float32)


def make_encoder(tmp_path, monkeypatch):
    """Run normal encoder initialization with a lightweight recognition model."""
    model_file = tmp_path / "recognition.onnx"
    model_file.write_bytes(b"placeholder")
    monkeypatch.setattr(
        "ai.embeddings.encoder.model_zoo.get_model",
        lambda *_args, **_kwargs: FakeRecognitionModel(),
    )
    return FaceEncoder(model_name=model_file)


def test_encoder_aligns_and_normalizes_embedding(tmp_path, monkeypatch):
    face = FakeFace(
        [[30, 30], [70, 30], [50, 50], [35, 75], [65, 75]]
    )
    frame = np.zeros((100, 100, 3), dtype=np.uint8)

    result = make_encoder(tmp_path, monkeypatch).encode(face, frame)

    np.testing.assert_allclose(result, [1 / np.sqrt(5), 2 / np.sqrt(5)])


def test_encoder_batch_preserves_model_order(tmp_path, monkeypatch):
    faces = [
        FakeFace([[30, 30], [70, 30], [50, 50], [35, 75], [65, 75]]),
        FakeFace([[130, 30], [170, 30], [150, 50], [135, 75], [165, 75]]),
    ]
    frame = np.zeros((200, 200, 3), dtype=np.uint8)

    result = make_encoder(tmp_path, monkeypatch).encode_batch(faces, frame)

    np.testing.assert_allclose(result[0], [1 / np.sqrt(5), 2 / np.sqrt(5)])
    np.testing.assert_allclose(result[1], [2 / np.sqrt(13), 3 / np.sqrt(13)])


@pytest.mark.parametrize(
    "landmarks",
    [None, [], [[1, 2]], [[1, 2]] * 4, [[1, 2], [3, 4], [5, 6], [7, 8], [9, float("nan")]]],
)
def test_encoder_rejects_invalid_landmarks(landmarks, tmp_path, monkeypatch):
    face = FakeFace(landmarks)
    frame = np.zeros((100, 100, 3), dtype=np.uint8)

    with pytest.raises(ValueError, match="five finite points"):
        make_encoder(tmp_path, monkeypatch).encode(face, frame)


def test_encoder_rejects_invalid_image(tmp_path, monkeypatch):
    face = FakeFace([[30, 30], [70, 30], [50, 50], [35, 75], [65, 75]])

    with pytest.raises(ValueError, match="Image is None"):
        make_encoder(tmp_path, monkeypatch).encode(face, None)



def test_encoder_requires_recognition_model(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise OSError("Model package is unavailable")

    monkeypatch.setattr("ai.embeddings.encoder.ensure_available", unavailable)
    with pytest.raises(RuntimeError, match="Unable to resolve InsightFace model package"):
        FaceEncoder(model_name="unknown-package")


def test_encoder_resolves_recognition_model_in_custom_directory(tmp_path, monkeypatch):
    model_file = tmp_path / "recognition.onnx"
    model_file.write_bytes(b"placeholder")

    class FakeModel:
        taskname = "recognition"

    monkeypatch.setattr(
        "ai.embeddings.encoder.model_zoo.get_model",
        lambda *_args, **_kwargs: FakeModel(),
    )

    resolved = FaceEncoder._resolve_model_path(tmp_path)

    assert resolved == model_file
