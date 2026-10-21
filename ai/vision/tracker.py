"""Lightweight IoU-based multi-face tracker."""

from dataclasses import dataclass

import numpy as np


@dataclass
class Track:
    track_id: int
    bbox: np.ndarray
    missed_frames: int = 0
    detection_index: int | None = None


class IoUTracker:
    """Maintain stable IDs across detector frames using one-to-one IoU matching."""

    def __init__(self, iou_threshold: float = 0.3, max_missing_frames: int = 5):
        if not 0.0 <= iou_threshold <= 1.0:
            raise ValueError("iou_threshold must be between 0 and 1")
        if max_missing_frames < 0:
            raise ValueError("max_missing_frames must be non-negative")
        self.iou_threshold = iou_threshold
        self.max_missing_frames = max_missing_frames
        self._next_id = 1
        self._tracks: dict[int, Track] = {}

    @staticmethod
    def _iou(a: np.ndarray, b: np.ndarray) -> float:
        x1 = max(a[0], b[0])
        y1 = max(a[1], b[1])
        x2 = min(a[2], b[2])
        y2 = min(a[3], b[3])
        intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
        area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
        area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
        union = area_a + area_b - intersection
        return intersection / union if union else 0.0

    def active_ids(self) -> set[int]:
        """Track identifiers retained by the tracker, including short occlusions."""
        return set(self._tracks)

    def update(self, boxes) -> list[Track]:
        detections = [np.asarray(box, dtype=np.float32) for box in boxes]
        if any(
            box.shape != (4,) or not np.all(np.isfinite(box))
            for box in detections
        ):
            raise ValueError("Every detection box must contain four finite coordinates")

        for track in self._tracks.values():
            track.detection_index = None

        unmatched_tracks = set(self._tracks)
        unmatched_detections = set(range(len(detections)))

        candidates = sorted(
            (
                self._iou(track.bbox, box),
                track_id,
                index,
            )
            for track_id, track in self._tracks.items()
            for index, box in enumerate(detections)
        )

        for score, track_id, index in reversed(candidates):
            if score < self.iou_threshold:
                break
            if track_id not in unmatched_tracks or index not in unmatched_detections:
                continue
            track = self._tracks[track_id]
            track.bbox = detections[index].copy()
            track.missed_frames = 0
            track.detection_index = index
            unmatched_tracks.remove(track_id)
            unmatched_detections.remove(index)

        for track_id in unmatched_tracks:
            self._tracks[track_id].missed_frames += 1

        for index in sorted(unmatched_detections):
            track_id = self._next_id
            self._next_id += 1
            self._tracks[track_id] = Track(
                track_id=track_id,
                bbox=detections[index].copy(),
                detection_index=index,
            )

        self._tracks = {
            track_id: track
            for track_id, track in self._tracks.items()
            if track.missed_frames <= self.max_missing_frames
        }
        return [self._tracks[track_id] for track_id in sorted(self._tracks)]
