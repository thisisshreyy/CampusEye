"""Common camera-source interface for CampusEye frame acquisition."""

from __future__ import annotations

from abc import ABC, abstractmethod


class CameraSource(ABC):
    """Minimal interface consumed by the CampusEye Vision Engine."""

    @abstractmethod
    def read(self):
        """Return the next BGR frame or raise RuntimeError."""
        raise NotImplementedError

    @abstractmethod
    def release(self) -> None:
        """Release the underlying camera resource."""
        raise NotImplementedError

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.release()
