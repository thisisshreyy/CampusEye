import numpy as np
import pytest

from ai.vision.temporal import TemporalConfirmation


def test_temporal_confirmation_requires_consistent_observations():
    confirmation = TemporalConfirmation(
        min_observations=3,
        max_frame_gap=2,
        min_embedding_similarity=0.9,
    )
    embedding = np.array([1.0, 0.0], dtype=np.float32)

    assert confirmation.observe(1, embedding, 0) is False
    assert confirmation.observe(1, embedding, 1) is False
    assert confirmation.observe(1, embedding, 2) is True


def test_temporal_confirmation_resets_after_large_gap():
    confirmation = TemporalConfirmation(min_observations=2, max_frame_gap=1)
    embedding = np.array([1.0, 0.0], dtype=np.float32)

    assert confirmation.observe(1, embedding, 0) is False
    assert confirmation.observe(1, embedding, 3) is False


def test_temporal_confirmation_resets_on_embedding_drift():
    confirmation = TemporalConfirmation(
        min_observations=2,
        min_embedding_similarity=0.95,
    )

    assert confirmation.observe(1, [1.0, 0.0], 0) is False
    assert confirmation.observe(1, [0.0, 1.0], 1) is False
    assert confirmation.observe(1, [0.0, 1.0], 2) is True


@pytest.mark.parametrize(
    "track_id, frame_index",
    [(0, 0), (1, -1)],
)
def test_temporal_confirmation_rejects_invalid_indices(track_id, frame_index):
    with pytest.raises(ValueError):
        TemporalConfirmation().observe(track_id, [1.0, 0.0], frame_index)


def test_temporal_confirmation_rejects_invalid_embedding():
    with pytest.raises(ValueError):
        TemporalConfirmation().observe(1, [0.0, 0.0], 0)
