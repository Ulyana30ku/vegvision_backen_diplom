from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

import cv2


Frame = Any


class FrameSource(ABC):
    @abstractmethod
    def read_frame(self, timeout_seconds: Optional[float] = None) -> Frame:
        """Return one frame from a source."""

    @abstractmethod
    def close(self) -> None:
        """Release source resources."""


class CameraProvider(FrameSource, ABC):
    """Marker abstraction for camera backends (RTSP, CameraLink SDK, etc)."""


class OpenCVCameraProvider(CameraProvider):
    def __init__(self, stream_url: str) -> None:
        self.stream_url = stream_url
        self._capture: Optional[cv2.VideoCapture] = None

    def _ensure_capture(self) -> cv2.VideoCapture:
        if self._capture is None:
            self._capture = cv2.VideoCapture(self.stream_url)
            if not self._capture.isOpened():
                self._capture.release()
                self._capture = None
                raise RuntimeError("Failed to connect to camera stream")
        return self._capture

    def read_frame(self, timeout_seconds: Optional[float] = None) -> Frame:
        capture = self._ensure_capture()

        ok, frame = capture.read()
        if not ok:
            self.close()
            raise RuntimeError("Failed to read frame from camera")

        return frame

    def close(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
