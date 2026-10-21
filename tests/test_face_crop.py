import numpy as np
import pytest

from ai.preprocessing.align import crop_face


def test_crop_face_clips_to_frame():
    frame = np.zeros((100, 120, 3), dtype=np.uint8)
    crop = crop_face(frame, (-10, 20, 60, 130))
    assert crop.shape == (80, 60, 3)


def test_crop_face_returns_independent_array():
    frame = np.zeros((20, 20, 3), dtype=np.uint8)
    crop = crop_face(frame, (2, 3, 10, 12))
    crop[:] = 255
    assert np.all(frame[3:12, 2:10] == 0)


@pytest.mark.parametrize("bbox", [None, [1, 2, 3], [1, 2, float("nan"), 4]])
def test_crop_face_rejects_invalid_bbox(bbox):
    frame = np.zeros((20, 20, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        crop_face(frame, bbox)
