from __future__ import annotations

from datetime import datetime
from typing import Optional

import cv2
import numpy as np

from app.integrations.camera_provider import CameraProvider, Frame


class MockCameraProvider(CameraProvider):
    def __init__(self, width: int = 640, height: int = 360) -> None:
        self.width = width
        self.height = height
        self._closed = False

    def read_frame(self, timeout_seconds: Optional[float] = None) -> Frame:
        if self._closed:
            raise RuntimeError("Mock camera provider is closed")

        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"MOCK {timestamp}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        return frame

    def close(self) -> None:
        self._closed = True
