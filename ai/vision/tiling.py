"""Geometry primitives for overlapping multi-region face detection."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TileRegion:
    x: int
    y: int
    width: int
    height: int

    @property
    def x2(self) -> int:
        return self.x + self.width

    @property
    def y2(self) -> int:
        return self.y + self.height


def _positions(length: int, tile: int, stride: int) -> list[int]:
    if tile >= length:
        return [0]
    positions = list(range(0, length - tile + 1, stride))
    last = length - tile
    if positions[-1] != last:
        positions.append(last)
    return positions


def generate_overlapping_tiles(
    frame_width: int,
    frame_height: int,
    tile_width: int,
    tile_height: int,
    overlap: float = 0.2,
) -> list[TileRegion]:
    """Generate deterministic overlapping tiles that fully cover a frame."""
    dimensions = (frame_width, frame_height, tile_width, tile_height)
    if any(value <= 0 for value in dimensions):
        raise ValueError("Frame and tile dimensions must be positive")
    if not 0.0 <= overlap < 1.0:
        raise ValueError("overlap must be between 0 and 1")

    stride_x = max(1, int(tile_width * (1.0 - overlap)))
    stride_y = max(1, int(tile_height * (1.0 - overlap)))
    xs = _positions(frame_width, tile_width, stride_x)
    ys = _positions(frame_height, tile_height, stride_y)

    return [
        TileRegion(x=x, y=y, width=min(tile_width, frame_width - x), height=min(tile_height, frame_height - y))
        for y in ys
        for x in xs
    ]


def map_box_to_frame(box: list[float] | tuple[float, float, float, float], tile: TileRegion) -> np.ndarray:
    """Map a detector box from tile-local coordinates into frame coordinates."""
    if len(box) != 4:
        raise ValueError("box must contain four coordinates")
    x1, y1, x2, y2 = map(float, box)
    return np.array(
        [
            np.clip(x1 + tile.x, tile.x, tile.x2),
            np.clip(y1 + tile.y, tile.y, tile.y2),
            np.clip(x2 + tile.x, tile.x, tile.x2),
            np.clip(y2 + tile.y, tile.y, tile.y2),
        ],
        dtype=np.float32,
    )


def map_keypoints_to_frame(keypoints: np.ndarray, tile: TileRegion) -> np.ndarray:
    """Map five-point tile-local landmarks into full-frame coordinates."""
    points = np.asarray(keypoints, dtype=np.float32)
    if points.shape != (5, 2) or not np.all(np.isfinite(points)):
        raise ValueError("keypoints must have shape (5, 2) with finite values")
    return points + np.asarray([tile.x, tile.y], dtype=np.float32)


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


def nms(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float = 0.5) -> list[int]:
    """Return indices kept after global non-maximum suppression."""
    boxes = np.asarray(boxes, dtype=np.float32)
    scores = np.asarray(scores, dtype=np.float32)
    if boxes.ndim != 2 or boxes.shape[1] != 4:
        raise ValueError("boxes must have shape (N, 4)")
    if not np.all(np.isfinite(boxes)) or not np.all(np.isfinite(scores)):
        raise ValueError("boxes and scores must contain finite values")
    if scores.ndim != 1 or len(scores) != len(boxes):
        raise ValueError("scores must have shape (N,)")
    if not 0.0 <= iou_threshold <= 1.0:
        raise ValueError("iou_threshold must be between 0 and 1")

    order = np.argsort(-scores, kind="stable")
    keep: list[int] = []
    while len(order):
        current = int(order[0])
        keep.append(current)
        if len(order) == 1:
            break
        remaining = order[1:]
        order = np.array([idx for idx in remaining if _iou(boxes[current], boxes[idx]) <= iou_threshold])
    return keep
