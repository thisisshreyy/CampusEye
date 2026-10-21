import numpy as np
import pytest

from ai.vision.tiling import TileRegion, generate_overlapping_tiles, map_box_to_frame, nms


def test_overlapping_tiles_cover_frame_edges():
    tiles = generate_overlapping_tiles(1000, 600, 400, 300, overlap=0.2)
    assert tiles
    assert max(tile.x2 for tile in tiles) == 1000
    assert max(tile.y2 for tile in tiles) == 600
    assert min(tile.x for tile in tiles) == 0
    assert min(tile.y for tile in tiles) == 0


def test_tile_generation_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        generate_overlapping_tiles(100, 100, 50, 50, overlap=1.0)


def test_local_box_is_mapped_to_frame_coordinates():
    tile = TileRegion(x=300, y=200, width=400, height=300)
    box = map_box_to_frame((20, 30, 120, 130), tile)
    np.testing.assert_allclose(box, [320, 230, 420, 330])


def test_global_nms_deduplicates_overlapping_tile_detections():
    boxes = np.array([[100, 100, 200, 220], [105, 105, 205, 225], [500, 100, 600, 220]])
    scores = np.array([0.95, 0.80, 0.90])
    assert nms(boxes, scores, iou_threshold=0.5) == [0, 2]
