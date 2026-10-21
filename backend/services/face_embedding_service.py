from __future__ import annotations

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import FaceEmbedding, Student


def _decode(record: FaceEmbedding) -> np.ndarray | None:
    embedding = np.frombuffer(record.embedding, dtype=np.float32)
    if embedding.ndim != 1 or embedding.size == 0 or not np.all(np.isfinite(embedding)):
        return None
    norm = np.linalg.norm(embedding)
    if norm == 0:
        return None
    return embedding / norm


def load_all_embeddings(db: Session) -> dict[int, list[np.ndarray]]:
    """Load every valid enrollment sample without overwriting samples per student."""
    records = db.scalars(select(FaceEmbedding).join(Student).where(Student.consent_recorded_at.is_not(None)).order_by(FaceEmbedding.student_id, FaceEmbedding.id)).all()
    embeddings: dict[int, list[np.ndarray]] = {}
    for record in records:
        vector = _decode(record)
        if vector is not None:
            embeddings.setdefault(record.student_id, []).append(vector)
    return embeddings
