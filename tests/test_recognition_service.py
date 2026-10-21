import numpy as np

from backend.services.recognition_service import RecognitionService


def test_match_uses_multiple_embeddings_per_student():
    service = RecognitionService(threshold=0.8)
    service._gallery_ids = np.array([1, 1, 2], dtype=np.int64)
    service._gallery_matrix = np.array([
        [1.0, 0.0], [0.9, 0.4358899], [0.0, 1.0]
    ], dtype=np.float32)

    student_id, score = service.match(np.array([1.0, 0.0], dtype=np.float32))

    assert student_id == 1
    assert score > 0.99


def test_unknown_face_is_rejected():
    service = RecognitionService(threshold=0.9)
    service._gallery_ids = np.array([1], dtype=np.int64)
    service._gallery_matrix = np.array([[1.0, 0.0]], dtype=np.float32)

    student_id, score = service.match(np.array([0.0, 1.0], dtype=np.float32))

    assert student_id is None
    assert score == 0.0
