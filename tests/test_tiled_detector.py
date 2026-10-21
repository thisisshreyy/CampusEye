import numpy as np

from ai.detection.tiled_detector import TiledFaceDetector


class FakeFace:
    def __init__(self, bbox, score):
        self.bbox = np.asarray(bbox, dtype=np.float32)
        self.det_score = score
        x1, y1, x2, y2 = self.bbox
        self.kps = np.asarray(
            [
                [x1 + 10, y1 + 10],
                [x2 - 10, y1 + 10],
                [(x1 + x2) / 2, (y1 + y2) / 2],
                [x1 + 15, y2 - 15],
                [x2 - 15, y2 - 15],
            ],
            dtype=np.float32,
        )


class FakeDetector:
    def __init__(self):
        self.calls = 0

    def detect(self, image):
        call = self.calls
        self.calls += 1
        if call == 0:
            return [FakeFace((310, 10, 410, 110), 0.8)]
        if call == 1:
            return [
                FakeFace((10, 10, 110, 110), 0.95),
                FakeFace((200, 10, 300, 110), 0.7),
            ]
        return []


def test_tiled_detector_maps_landmarks_and_deduplicates_faces():
    detector = FakeDetector()
    tiled = TiledFaceDetector(
        detector,
        tile_width=500,
        tile_height=400,
        overlap=0.2,
        iou_threshold=0.5,
    )
    image = np.zeros((400, 800, 3), dtype=np.uint8)

    faces = tiled.detect(image)

    assert detector.calls > 1
    assert len(faces) == 2
    assert sorted(float(face.bbox[0]) for face in faces) == [310.0, 500.0]
    assert sorted(float(face.kps[0][0]) for face in faces) == [320.0, 510.0]


def test_tiled_detector_does_not_mutate_source_face():
    source_face = FakeFace((10, 10, 110, 110), 0.9)

    class OneFaceDetector:
        def detect(self, _image):
            return [source_face]

    tiled = TiledFaceDetector(OneFaceDetector(), tile_width=500, tile_height=400)
    tiled.detect(np.zeros((400, 400, 3), dtype=np.uint8))

    np.testing.assert_allclose(source_face.bbox, [10, 10, 110, 110])
    np.testing.assert_allclose(source_face.kps[0], [20, 20])
