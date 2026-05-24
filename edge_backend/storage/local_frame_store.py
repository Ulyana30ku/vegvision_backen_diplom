from __future__ import annotations

from pathlib import Path
from datetime import datetime
from uuid import uuid4
import cv2


class LocalFrameStore:
    def __init__(self, base_path: str = "edge_storage/frames") -> None:
        self.base = Path(base_path)
        self.base.mkdir(parents=True, exist_ok=True)

    def cleanup(self, max_files: int = 1000, ttl_seconds: int = 7 * 24 * 3600) -> None:
        files = sorted(self.base.iterdir(), key=lambda p: p.stat().st_mtime)
        # remove files older than TTL
        now_ts = datetime.utcnow().timestamp()
        for p in files:
            try:
                mtime = p.stat().st_mtime
                if now_ts - mtime > ttl_seconds:
                    p.unlink()
            except Exception:
                continue
        # enforce max files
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
        ok = cv2.imwrite(str(path), frame)
        if not ok:
            raise RuntimeError("Failed to write frame to local storage")
        return str(path)
