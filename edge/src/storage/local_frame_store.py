from __future__ import annotations

from pathlib import Path
from datetime import datetime
from uuid import uuid4
import cv2


class LocalFrameStore:
    def __init__(self, base_path: str = "edge_storage/frames", jpeg_quality: int = 85) -> None:
        self.base = Path(base_path)
        self.base.mkdir(parents=True, exist_ok=True)
        self.jpeg_quality = max(1, min(int(jpeg_quality), 100))

    def cleanup(self, max_files: int = 1000, ttl_seconds: int = 7 * 24 * 3600) -> None:
        files = sorted(self.base.iterdir(), key=lambda p: p.stat().st_mtime)

        now_ts = datetime.utcnow().timestamp()
        for p in files:
            try:
                mtime = p.stat().st_mtime
                if now_ts - mtime > ttl_seconds:
                    p.unlink()
            except Exception:
                continue

        files = sorted(self.base.iterdir(), key=lambda p: p.stat().st_mtime)
        if len(files) <= max_files:
            return
        remove_count = len(files) - max_files
        for p in files[:remove_count]:
            try:
                p.unlink()
            except Exception:
                continue

    def save(self, frame) -> str:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{ts}_{uuid4().hex}.jpg"
        path = self.base / filename
        ok, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality],
        )
        if not ok:
            raise RuntimeError("Failed to encode frame to JPEG")

        path.write_bytes(buffer.tobytes())
        return str(path)
