"""Temporal stability checks for face-track observations."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class TrackObservation:
    """Recent recognition evidence associated with one tracked face."""

    count: int
    last_frame: int
    embedding: np.ndarray


class TemporalConfirmation:
    """Confirm a track only after consistent observations over time."""

    def __init__(
        self,
        min_observations: int = 3,
        max_frame_gap: int = 2,
        min_embedding_similarity: float = 0.80,
    ):
        if min_observations < 1:
            raise ValueError("min_observations must be positive")
        if max_frame_gap < 0:
            raise ValueError("max_frame_gap must be non-negative")
        if not 0.0 <= min_embedding_similarity <= 1.0:
            raise ValueError("min_embedding_similarity must be between 0 and 1")

        self.min_observations = min_observations
        self.max_frame_gap = max_frame_gap
        self.min_embedding_similarity = min_embedding_similarity
        self._tracks: dict[int, TrackObservation] = {}

    @staticmethod
    def _normalize(embedding) -> np.ndarray:
        vector = np.asarray(embedding, dtype=np.float32)
        if vector.ndim != 1 or vector.size == 0:
            raise ValueError("Embedding must be a non-empty one-dimensional vector")
        if not np.all(np.isfinite(vector)):
            raise ValueError("Embedding values must be finite")
        norm = np.linalg.norm(vector)
        if norm == 0:
            raise ValueError("Embedding must not be zero")
        return vector / norm

    def observe(self, track_id: int, embedding, frame_index: int) -> bool:
        """Record one observation and return whether the track is confirmed."""
        if track_id < 1:
            raise ValueError("track_id must be positive")
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        vector = self._normalize(embedding)
        previous = self._tracks.get(track_id)

        if previous is None or frame_index - previous.last_frame > self.max_frame_gap:
            observation = TrackObservation(1, frame_index, vector)
            self._tracks[track_id] = observation
            return self.min_observations == 1

        similarity = float(np.dot(previous.embedding, vector))
        if similarity < self.min_embedding_similarity:
            self._tracks[track_id] = TrackObservation(1, frame_index, vector)
            return self.min_observations == 1

        count = previous.count + 1
        averaged = self._normalize(previous.embedding * previous.count + vector)
        self._tracks[track_id] = TrackObservation(count, frame_index, averaged)
        return count >= self.min_observations

    def clear(self, track_id: int) -> None:
        """Forget one track."""
        self._tracks.pop(track_id, None)

    def prune(self, active_track_ids: set[int]) -> None:
        """Release observations for tracks evicted by the motion tracker."""
        for track_id in tuple(self._tracks):
            if track_id not in active_track_ids:
                del self._tracks[track_id]

    def reset(self) -> None:
        """Forget all track history."""
        self._tracks.clear()
