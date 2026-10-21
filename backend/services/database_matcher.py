from __future__ import annotations

import threading
from ai.config import FACE_MATCH_MARGIN

import numpy as np
from sqlalchemy.orm import Session

from backend.services.face_embedding_service import load_all_embeddings


class DatabaseFaceMatcher:
    """Fast cosine matcher over every enrollment sample."""

    def __init__(self, threshold=0.45):
        self.threshold = float(threshold)
        self.registered_embeddings: dict[int, list[np.ndarray]] = {}
        self._gallery_ids = np.empty(0, dtype=np.int64)
        self._gallery_matrix = np.empty((0, 0), dtype=np.float32)
        self._lock = threading.RLock()

    @staticmethod
    def _normalize(embedding) -> np.ndarray:
        vector = np.asarray(embedding, dtype=np.float32)
        if vector.ndim != 1 or vector.size == 0 or not np.all(np.isfinite(vector)):
            raise ValueError("Embedding must be a finite one-dimensional vector")
        norm = np.linalg.norm(vector)
        if norm == 0:
            raise ValueError("Embedding has zero norm")
        return vector / norm

    def load_embeddings(self, db: Session):
        grouped = load_all_embeddings(db)
        rows = [
            (student_id, sample) for student_id, samples in grouped.items() for sample in samples
        ]
        if not rows:
            self.clear()
            return

        dimensions = {sample.size for _, sample in rows}
        if len(dimensions) != 1:
            raise RuntimeError("Stored face embeddings have inconsistent dimensions")

        gallery_ids = np.asarray([student_id for student_id, _ in rows], dtype=np.int64)
        gallery_matrix = np.vstack([sample for _, sample in rows]).astype(np.float32, copy=False)
        with self._lock:
            self.registered_embeddings = grouped
            self._gallery_ids = gallery_ids
            self._gallery_matrix = gallery_matrix

    def clear(self) -> None:
        with self._lock:
            self.registered_embeddings = {}
            self._gallery_ids = np.empty(0, dtype=np.int64)
            self._gallery_matrix = np.empty((0, 0), dtype=np.float32)

    def _choose_identity(self, scores, student_ids):
        """Compare distinct people, rather than two photos of the same person."""
        ranked = {}
        for student_id, score in zip(student_ids, scores):
            key = int(student_id)
            ranked[key] = max(ranked.get(key, -1.0), float(score))
        candidates = sorted(ranked.items(), key=lambda item: item[1], reverse=True)
        if not candidates:
            return None, -1.0
        student_id, score = candidates[0]
        runner_up = candidates[1][1] if len(candidates) > 1 else -1.0
        if score < self.threshold or score - runner_up < FACE_MATCH_MARGIN:
            return None, score
        return student_id, score

    def match(self, query_embedding):
        query = self._normalize(query_embedding)
        with self._lock:
            if self._gallery_matrix.size:
                if self._gallery_matrix.shape[1] != query.size:
                    raise ValueError(
                        "Embedding dimension does not match the registered face gallery"
                    )
                return self._choose_identity(self._gallery_matrix @ query, self._gallery_ids)
            samples = [
                (student_id, float(np.dot(query, stored)))
                for student_id, vectors in self.registered_embeddings.items()
                for stored in vectors
            ]
            return self._choose_identity(
                [score for _, score in samples], [sid for sid, _ in samples]
            )

    def match_many(self, embeddings):
        return [self.match(embedding) for embedding in embeddings]
