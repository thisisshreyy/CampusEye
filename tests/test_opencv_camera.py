import numpy as np
import pytest

from ai.capture.opencv import OpenCVCamera, RTSPCamera, create_camera


class FakeCapture:
    def __init__(self, opened=True):
        self.opened = opened
        self.released = False

    def isOpened(self):
        return self.opened

    def read(self):
        return True, np.zeros((10, 20, 3), dtype=np.uint8)

    def release(self):
        self.released = True


def test_opencv_camera_reads_and_releases(monkeypatch):
    capture = FakeCapture()
    monkeypatch.setattr(
        "ai.capture.opencv.cv2.VideoCapture",
        lambda source: capture,
    )

    camera = OpenCVCamera("sample")
    frame = camera.read()

    assert frame.shape == (10, 20, 3)
    assert camera.is_open
    camera.release()
    assert capture.released


def test_opencv_camera_rejects_unavailable_source(monkeypatch):
    capture = FakeCapture(opened=False)
    monkeypatch.setattr(
        "ai.capture.opencv.cv2.VideoCapture",
        lambda source: capture,
    )

    with pytest.raises(RuntimeError, match="Could not open camera source"):
        OpenCVCamera("sample")

    assert capture.released


def test_rtsp_camera_requires_rtsp_url():
    with pytest.raises(ValueError, match="rtsp://"):
        RTSPCamera("http://camera")


def test_create_camera_selects_rtsp(monkeypatch):
    capture = FakeCapture()
    monkeypatch.setattr(
        "ai.capture.opencv.cv2.VideoCapture",
        lambda source, *_args: capture,
    )

    camera = create_camera("rtsp://camera/stream")
    assert isinstance(camera, RTSPCamera)
    camera.release()
