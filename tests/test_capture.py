import cv2
import numpy as np
import pytest

from ai.capture.opencv import OpenCVCamera, RTSPCamera, create_camera


class FakeCapture:
    def __init__(self, source, *args):
        self.source = source
        self.opened = True
        self.released = False

    def isOpened(self):
        return self.opened

    def read(self):
        return True, np.zeros((8, 8, 3), dtype=np.uint8)

    def release(self):
        self.released = True
        self.opened = False


def test_opencv_camera_reads_and_releases(monkeypatch):
    created = []

    def factory(source):
        capture = FakeCapture(source)
        created.append(capture)
        return capture

    monkeypatch.setattr(cv2, "VideoCapture", factory)

    camera = OpenCVCamera(0)
    frame = camera.read()

    assert frame.shape == (8, 8, 3)
    assert camera.is_open

    camera.release()
    assert not camera.is_open
    assert created[0].released


def test_opencv_camera_rejects_unavailable_source(monkeypatch):
    class ClosedCapture(FakeCapture):
        def __init__(self, source, *args):
            super().__init__(source, *args)
            self.opened = False

    monkeypatch.setattr(cv2, "VideoCapture", ClosedCapture)

    with pytest.raises(RuntimeError, match="Could not open camera source"):
        OpenCVCamera("missing")


def test_opencv_camera_rejects_failed_frame(monkeypatch):
    class BrokenCapture(FakeCapture):
        def read(self):
            return False, None

    monkeypatch.setattr(cv2, "VideoCapture", BrokenCapture)

    camera = OpenCVCamera(0)
    with pytest.raises(RuntimeError, match="Could not read frame"):
        camera.read()
    camera.release()


def test_rtsp_camera_requires_rtsp_url(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", FakeCapture)

    with pytest.raises(ValueError, match="rtsp://"):
        RTSPCamera("http://camera.local/stream")


def test_camera_factory_selects_rtsp_source(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", FakeCapture)

    camera = create_camera("rtsp://camera.local/live")
    assert isinstance(camera, RTSPCamera)
    camera.release()


def test_rtsp_camera_reconnects_after_failed_frame(monkeypatch):
    created = []

    class FlakyCapture(FakeCapture):
        def __init__(self, source, *args):
            super().__init__(source, *args)
            self.fail = len(created) == 0

        def read(self):
            if self.fail:
                return False, None
            return True, np.ones((4, 4, 3), dtype=np.uint8)

    def factory(source, *args):
        capture = FlakyCapture(source, *args)
        created.append(capture)
        return capture

    monkeypatch.setattr(cv2, "VideoCapture", factory)
    camera = RTSPCamera("rtsp://camera.local/live", reconnect_attempts=1)
    frame = camera.read()
    assert frame.shape == (4, 4, 3)
    assert len(created) == 2
    camera.release()
