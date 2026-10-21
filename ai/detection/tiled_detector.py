"""Overlapping tiled face detection with global cross-tile deduplication."""

from copy import copy

import numpy as np

from ai.vision.tiling import (
    generate_overlapping_tiles,
    map_box_to_frame,
    map_keypoints_to_frame,
    nms,
)


class TiledFaceDetector:
    """Run an existing face detector on overlapping tiles and fuse detections."""

    def __init__(
        self,
        detector,
        tile_width: int = 960,
        tile_height: int = 540,
        overlap: float = 0.2,
        iou_threshold: float = 0.5,
    ):
        self.detector = detector
        self.tile_width = tile_width
        self.tile_height = tile_height
        self.overlap = overlap
        self.iou_threshold = iou_threshold

    def detect(self, image):
        if image is None:
            raise ValueError("Image is None")
        frame_height, frame_width = image.shape[:2]
        tiles = generate_overlapping_tiles(
            frame_width,
            frame_height,
            self.tile_width,
            self.tile_height,
            self.overlap,
        )

        detections = []
        boxes = []
        scores = []

        for tile in tiles:
            crop = image[tile.y : tile.y2, tile.x : tile.x2]
            faces = self.detector.detect(crop)
            for face in faces:
                mapped_face = copy(face)
                bbox = map_box_to_frame(mapped_face.bbox, tile)
                mapped_face.bbox = bbox
                if hasattr(mapped_face, "kps"):
                    mapped_face.kps = map_keypoints_to_frame(mapped_face.kps, tile)
                detections.append(mapped_face)
                boxes.append(bbox)
                scores.append(float(getattr(face, "det_score", 0.0)))

        if not detections:
            return []

        keep = nms(np.asarray(boxes), np.asarray(scores), self.iou_threshold)
        return [detections[index] for index in keep]
