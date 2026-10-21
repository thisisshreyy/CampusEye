"""OpenCV-backed camera sources for webcams, files, and RTSP/IP cameras."""

from __future__ import annotations

from typing import Any
import time

import cv2

from ai.capture.base import CameraSource


class OpenCVCamera(CameraSource):
    """Read BGR frames from any OpenCV-compatible video source.

    Sources may be a local device index, a video file, or a network URL such
    as an RTSP stream. The Vision Engine remains independent of the transport
    used to acquire frames.
    """

    def __init__(self, source: Any = 0, backend: int | None = None):
        self.source = source
        self.backend = backend
        self._capture = self._open()

    def _open(self):
        capture = (
            cv2.VideoCapture(self.source, self.backend)
            if self.backend is not None
            else cv2.VideoCapture(self.source)
        )
        if not capture.isOpened():
            capture.release()
            raise RuntimeError("Could not open camera source")
        return capture

    @property
    def is_open(self) -> bool:
        return bool(self._capture and self._capture.isOpened())

    def read(self):
        if not self.is_open:
            raise RuntimeError("Camera source is not open")

        ok, frame = self._capture.read()
        if not ok or frame is None:
            raise RuntimeError("Could not read frame from camera source")
        return frame

    def release(self) -> None:
        if self._capture is not None:
            self._capture.release()



class RTSPCamera(OpenCVCamera):
    """Open an RTSP CCTV/IP-camera stream through OpenCV."""

    def __init__(self, url: str, backend: int | None = None, reconnect_attempts: int = 3):
        if not url or not url.lower().startswith("rtsp://"):
            raise ValueError("RTSP camera URL must start with rtsp://")
        if reconnect_attempts < 0:
            raise ValueError("reconnect_attempts must be non-negative")
        self.reconnect_attempts = reconnect_attempts
        super().__init__(url, backend=backend)

    def _open(self):
        # FFmpeg open/read deadlines bound unreachable-stream and shutdown waits.
        # A backend without timeout support fails to open instead of silently
        # reverting to an unbounded VideoCapture call.
        capture = cv2.VideoCapture(
            self.source, self.backend if self.backend is not None else cv2.CAP_FFMPEG,
            [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 3000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 3000],
        )
        if not capture.isOpened():
            capture.release()
            raise RuntimeError("Could not open camera source within the connection deadline")
        return capture

    def read(self):
        last_error = None
        for attempt in range(self.reconnect_attempts + 1):
            try:
                return super().read()
            except RuntimeError as exc:
                last_error = exc
                self.release()
                if attempt >= self.reconnect_attempts:
                    break
                time.sleep(min(2.0, 0.25 * (2 ** attempt)))
                self._capture = self._open()
        raise RuntimeError(f"RTSP stream unavailable after reconnect attempts: {last_error}")


def create_camera(source: Any = 0) -> CameraSource:
    """Create the appropriate camera source for a device or RTSP URL."""
    if isinstance(source, str) and source.lower().startswith("rtsp://"):
        return RTSPCamera(source)
    return OpenCVCamera(source)
