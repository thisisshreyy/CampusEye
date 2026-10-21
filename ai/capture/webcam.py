"""Backward-compatible webcam source.

Use ai.capture.opencv.OpenCVCamera for new camera integrations.
"""

from ai.capture.opencv import OpenCVCamera


class Camera(OpenCVCamera):
    """Compatibility alias for the original local webcam API."""

