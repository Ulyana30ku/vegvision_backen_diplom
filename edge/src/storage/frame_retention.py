from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def cleanup_old_raw_frames(base_path: str | Path, max_files: int = 1000, ttl_seconds: int = 7 * 24 * 3600) -> None:
    base = Path(base_path)
    if not base.exists():
        return

    files = sorted((p for p in base.iterdir() if p.is_file()), key=lambda p: p.stat().st_mtime)

    now_ts = datetime.utcnow().timestamp()
    for path in files:
        try:
            if now_ts - path.stat().st_mtime > ttl_seconds:
                path.unlink()
        except Exception:
            continue

    files = sorted((p for p in base.iterdir() if p.is_file()), key=lambda p: p.stat().st_mtime)
    if len(files) <= max_files:
        return

    remove_count = len(files) - max_files
    for path in files[:remove_count]:
        try:
            path.unlink()
        except Exception:
            continue


def cleanup_db_tables() -> dict:
    logger.debug("cleanup_db_tables.skipped: edge module does not have direct DB access")
    return {}
