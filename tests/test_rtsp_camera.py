import pytest

from ai.capture.opencv import RTSPCamera


def test_negative_reconnect_attempts_are_rejected():
    with pytest.raises(ValueError):
        RTSPCamera("rtsp://camera/stream", reconnect_attempts=-1)
