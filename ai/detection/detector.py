"""InsightFace-backed face detection without recognition inference."""

from __future__ import annotations

import threading

from pathlib import Path
from types import SimpleNamespace

import numpy as np
from insightface import model_zoo
from insightface.app import FaceAnalysis


class FaceDetector:
    """Run only the InsightFace detection model on BGR frames."""

    def __init__(self, providers=None, det_size=(640, 640), model_path=None, model_name="buffalo_l"):
        self._inference_lock = threading.Lock()
        self.providers = providers or ["CPUExecutionProvider"]
        self.det_size = det_size
        self.model_path = self._resolve_model_path(model_path)

        if self.model_path is not None:
            self.app = None
            self.model = model_zoo.get_model(
                str(self.model_path),
                providers=self.providers,
            )
            if self.model is None or getattr(self.model, "taskname", None) != "detection":
                raise RuntimeError(
                    f"Configured model is not a face detection model: {self.model_path}"
                )
            if not getattr(self.model, "use_kps", False):
                raise RuntimeError("Configured face detector must provide five-point landmarks")
            ctx_id = 0 if "CUDAExecutionProvider" in self.providers else -1
            self.model.prepare(ctx_id=ctx_id, input_size=det_size)
        else:
            self.app = FaceAnalysis(
                name=model_name,
                allowed_modules=["detection"],
                providers=self.providers,
            )
            ctx_id = 0 if "CUDAExecutionProvider" in self.providers else -1
            self.app.prepare(ctx_id=ctx_id, det_size=det_size)

    @staticmethod
    def _resolve_model_path(model_path):
        if not model_path:
            return None
        path = Path(model_path).expanduser()
        if not path.is_file():
            raise RuntimeError(f"Face detection model file does not exist: {path}")
        return path

    def detect(self, image):
        """Serialize model access across CCTV, enrollment and demo requests."""
        with self._inference_lock:
            return self._detect(image)

    def _detect(self, image):
        if image is None:
            raise ValueError("Image is None")
        if not isinstance(image, np.ndarray):
            raise TypeError("Image must be a NumPy array")
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Image must be a BGR image with three channels")
        if self.model_path is not None:
            raw = self.model.detect(image, input_size=self.det_size)
            if isinstance(raw, tuple) and len(raw) == 2:
                bboxes, keypoints = raw
                faces = []
                for index, box in enumerate(np.asarray(bboxes, dtype=np.float32)):
                    if box.shape != (5,) or not np.all(np.isfinite(box)):
                        continue
                    kps = None if keypoints is None else np.asarray(keypoints[index], dtype=np.float32)
                    faces.append(SimpleNamespace(
                        bbox=box[:4].copy(),
                        det_score=float(box[4]),
                        kps=kps.copy() if kps is not None else None,
                    ))
                return faces
            return raw
        return self.app.get(image)
