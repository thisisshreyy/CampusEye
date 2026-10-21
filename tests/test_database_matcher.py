import numpy as np
import pytest

from backend.services.database_matcher import DatabaseFaceMatcher


def test_match_returns_student_above_threshold():
    matcher = DatabaseFaceMatcher(threshold=0.8)
    matcher.registered_embeddings = {
        1: [np.array([1.0, 0.0], dtype=np.float32)],
        2: [np.array([0.0, 1.0], dtype=np.float32)],
    }

    student_id, score = matcher.match([0.98, 0.2])

    assert student_id == 1
    assert score > 0.8


def test_match_rejects_unknown_face():
    matcher = DatabaseFaceMatcher(threshold=0.95)
    matcher.registered_embeddings = {
        1: [np.array([1.0, 0.0], dtype=np.float32)],
    }

    student_id, score = matcher.match([0.7, 0.7])

    assert student_id is None
    assert score < 0.95


def test_match_returns_no_match_when_database_is_empty():
    matcher = DatabaseFaceMatcher()

    student_id, score = matcher.match([1.0, 0.0])

    assert student_id is None
    assert score == -1.0


def test_match_rejects_zero_norm_query():
    matcher = DatabaseFaceMatcher()
    with pytest.raises(ValueError, match="zero norm"):
        matcher.match([0.0, 0.0])


def test_match_uses_all_samples_for_each_student():
    matcher = DatabaseFaceMatcher(threshold=0.9)
    matcher.registered_embeddings = {
        1: [np.array([1.0, 0.0], dtype=np.float32), np.array([0.0, 1.0], dtype=np.float32)],
        2: [np.array([-1.0, 0.0], dtype=np.float32)],
    }
    student_id, score = matcher.match([0.0, 0.98])
    assert student_id == 1
    assert score > 0.9


def test_clear_removes_both_grouped_and_matrix_gallery():
    matcher = DatabaseFaceMatcher()
    matcher.registered_embeddings = {1: [np.array([1.0, 0.0], dtype=np.float32)]}
    matcher._gallery_ids = np.array([1], dtype=np.int64)
    matcher._gallery_matrix = np.array([[1.0, 0.0]], dtype=np.float32)

    matcher.clear()

    assert matcher.registered_embeddings == {}
    assert matcher._gallery_ids.size == 0
    assert matcher._gallery_matrix.size == 0
