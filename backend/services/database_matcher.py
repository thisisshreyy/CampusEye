from __future__ import annotations

import threading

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
        rows = [(student_id, sample) for student_id, samples in grouped.items() for sample in samples]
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

    def _matrix_match(self, query: np.ndarray):
        if self._gallery_matrix.size == 0:
            return None, -1.0
        if self._gallery_matrix.shape[1] != query.size:
            raise ValueError("Embedding dimension does not match the registered face gallery")
        scores = self._gallery_matrix @ query
        index = int(np.argmax(scores))
        best_score = float(scores[index])
        student_id = int(self._gallery_ids[index])
        if best_score < self.threshold:
            return None, best_score
        return student_id, best_score

    def match(self, query_embedding):
        query = self._normalize(query_embedding)
        with self._lock:
            if self._gallery_matrix.size:
                return self._matrix_match(query)

            best_student_id = None
            best_score = -1.0
            for student_id, samples in self.registered_embeddings.items():
                for stored in samples:
                    score = float(np.dot(query, stored))
                    if score > best_score:
                        best_score = score
                        best_student_id = student_id
            if best_score < self.threshold:
                return None, best_score
            return best_student_id, best_score

    def match_many(self, embeddings):
        queries = np.vstack([self._normalize(item) for item in embeddings]) if embeddings else np.empty((0, 0), dtype=np.float32)
        if not len(queries):
            return []
        with self._lock:
            if self._gallery_matrix.size:
                if self._gallery_matrix.shape[1] != queries.shape[1]:
                    raise ValueError("Embedding dimension does not match the registered face gallery")
                scores = queries @ self._gallery_matrix.T
                indices = np.argmax(scores, axis=1)
                return [
                    (None if float(scores[row, index]) < self.threshold else int(self._gallery_ids[index]), float(scores[row, index]))
                    for row, index in enumerate(indices)
                ]
            return [self.match(query) for query in queries]
