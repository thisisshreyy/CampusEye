import pytest

from ai.vision.tracker import IoUTracker


def test_tracker_keeps_id_for_overlapping_detection():
    tracker = IoUTracker(iou_threshold=0.3)
    first = tracker.update([[10, 10, 100, 100]])
    second = tracker.update([[15, 15, 105, 105]])

    assert first[0].track_id == second[0].track_id


def test_tracker_creates_and_removes_tracks_after_missing_frames():
    tracker = IoUTracker(max_missing_frames=1)
    first = tracker.update([[10, 10, 100, 100]])
    assert len(first) == 1

    assert len(tracker.update([])) == 1
    assert len(tracker.update([])) == 0


def test_tracker_rejects_invalid_boxes():
    with pytest.raises(ValueError):
        IoUTracker().update([[1, 2, 3]])



def test_tracker_uses_one_to_one_assignment():
    tracker = IoUTracker(iou_threshold=0.1)
    first = tracker.update(
        [
            [0, 0, 100, 100],
            [80, 0, 180, 100],
        ]
    )
    second = tracker.update(
        [
            [40, 0, 140, 100],
            [80, 0, 180, 100],
        ]
    )

    assert len(second) == 2
    assert {track.track_id for track in second} == {
        track.track_id for track in first
    }


def test_tracker_rejects_non_finite_boxes():
    import numpy as np

    with pytest.raises(ValueError):
        IoUTracker().update([[0, 0, np.nan, 10]])


def test_tracker_exposes_detection_indices_for_current_tracks():
    tracker = IoUTracker()
    tracks = tracker.update([[0, 0, 100, 100], [200, 0, 300, 100]])

    assert [track.detection_index for track in tracks] == [0, 1]

    tracks = tracker.update([[205, 0, 305, 100], [5, 0, 105, 100]])
    current = {track.track_id: track.detection_index for track in tracks}

    assert current[1] == 1
    assert current[2] == 0
