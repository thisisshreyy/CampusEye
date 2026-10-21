"""InsightFace recognition model and ArcFace preprocessing."""

from __future__ import annotations

import threading

from pathlib import Path

import numpy as np
from insightface import model_zoo
from insightface.utils import ensure_available
from insightface.utils import face_align


class FaceEncoder:
    """Generate normalized embeddings from aligned InsightFace detections."""

    def __init__(self, providers=None, model_name="buffalo_l"):
        self._inference_lock = threading.Lock()
        self.providers = providers or ["CPUExecutionProvider"]
        model_path = self._resolve_model_path(model_name)
        self.model = model_zoo.get_model(
            str(model_path),
            providers=self.providers,
        )
        if self.model is None or getattr(self.model, "taskname", None) != "recognition":
            raise RuntimeError(f"Configured model is not a recognition model: {model_path}")
        ctx_id = 0 if "CUDAExecutionProvider" in self.providers else -1
        self.model.prepare(ctx_id)

    @staticmethod
    def _resolve_model_path(model_name) -> Path:
        path = Path(str(model_name)).expanduser()
        if path.is_file():
            return path
        if path.is_dir():
            candidates = []
            for candidate in sorted(path.glob("*.onnx")):
                model = model_zoo.get_model(str(candidate), providers=["CPUExecutionProvider"])
                if model is not None and getattr(model, "taskname", None) == "recognition":
                    candidates.append(candidate)
            if len(candidates) != 1:
                raise RuntimeError(
                    f"Expected exactly one recognition ONNX model in {path}, "
                    f"found {len(candidates)}"
                )
            return candidates[0]

        try:
            model_dir = Path(
                ensure_available("models", str(model_name), root="~/.insightface")
            )
        except Exception as exc:
            raise RuntimeError(
                f"Unable to resolve InsightFace model package {model_name!r}"
            ) from exc

        recognition_models = []
        for candidate in sorted(model_dir.glob("*.onnx")):
            model = model_zoo.get_model(str(candidate), providers=["CPUExecutionProvider"])
            if model is not None and getattr(model, "taskname", None) == "recognition":
                recognition_models.append(candidate)

        if len(recognition_models) != 1:
            raise RuntimeError(
                f"Expected exactly one recognition ONNX model in {model_dir}, "
                f"found {len(recognition_models)}"
            )
        return recognition_models[0]

    @staticmethod
    def _normalize(embedding) -> np.ndarray:
        if embedding is None:
            raise ValueError("Embedding is missing")

        vector = np.asarray(embedding, dtype=np.float32)
        if vector.ndim != 1 or vector.size == 0:
            raise ValueError("Embedding must be a non-empty one-dimensional vector")
        if not np.all(np.isfinite(vector)):
            raise ValueError("Embedding values must be finite")
        norm = np.linalg.norm(vector)
        if norm == 0:
            raise ValueError("Invalid zero embedding")
        return vector / norm

    @staticmethod
    def _landmarks(face) -> np.ndarray:
        landmarks = np.asarray(getattr(face, "kps", []), dtype=np.float32)
        if landmarks.shape != (5, 2) or not np.all(np.isfinite(landmarks)):
            raise ValueError("Face landmarks must contain five finite points")
        return landmarks

    def _align(self, image, face) -> np.ndarray:
        if image is None:
            raise ValueError("Image is None")
        if not isinstance(image, np.ndarray):
            raise TypeError("Image must be a NumPy array")
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Image must be a BGR image with three channels")

        landmarks = self._landmarks(face)
        image_size = int(self.model.input_size[0])
        return face_align.norm_crop(image, landmarks, image_size=image_size)

    def encode(self, face, image) -> np.ndarray:
        """Align one detected face and run the recognition model."""
        aligned = self._align(image, face)
        with self._inference_lock:
            embedding = self.model.get_feat(aligned).flatten()
        return self._normalize(embedding)

    def encode_batch(self, faces, image) -> list[np.ndarray]:
        """Align and encode faces as one recognition-model batch."""
        if not faces:
            return []

        aligned = [self._align(image, face) for face in faces]
        with self._inference_lock:
            embeddings = self.model.get_feat(aligned)
        return [self._normalize(embedding) for embedding in embeddings]
