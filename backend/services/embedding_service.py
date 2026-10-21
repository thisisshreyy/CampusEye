import numpy as np

from sqlalchemy.orm import Session

from backend.models import FaceEmbedding


def save_embedding(
    db: Session,
    student_id: int,
    embedding
):
    embedding_array = np.asarray(
        embedding,
        dtype=np.float32
    )

    embedding_bytes = embedding_array.tobytes()

    face_embedding = FaceEmbedding(
        student_id=student_id,
        embedding=embedding_bytes
    )

    db.add(face_embedding)
    db.flush()

    return face_embedding


def load_embedding(
    face_embedding: FaceEmbedding
):
    return np.frombuffer(
        face_embedding.embedding,
        dtype=np.float32
    )