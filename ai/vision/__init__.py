"""CampusEye Vision Engine primitives."""

from ai.vision.temporal import TemporalConfirmation
from ai.vision.tiling import (
    TileRegion,
    generate_overlapping_tiles,
    map_box_to_frame,
    map_keypoints_to_frame,
    nms,
)

__all__ = [
    "TemporalConfirmation",
    "TileRegion",
    "generate_overlapping_tiles",
    "map_box_to_frame",
    "map_keypoints_to_frame",
    "nms",
]
