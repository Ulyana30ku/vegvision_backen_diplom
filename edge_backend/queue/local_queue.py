import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class LocalQueue:
    def __init__(self, db_path: str = "edge_storage/local_queue.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._init()

    def _init(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS local_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT,
                storage_path TEXT NOT NULL,
                payload TEXT,
                attempts INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                last_error TEXT
            )
            """
        )
        self.conn.commit()

    def enqueue(self, storage_path: str, event_id: Optional[str] = None, payload: Optional[Dict[str, Any]] = None) -> int:
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO local_jobs (event_id, storage_path, payload, created_at) VALUES (?, ?, ?, ?)",
            (event_id, storage_path, json.dumps(payload or {}), datetime.utcnow().isoformat()),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_pending(self, limit: int = 10) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT id, event_id, storage_path, payload, attempts, status, created_at, last_error FROM local_jobs WHERE status='pending' ORDER BY id LIMIT ?", (limit,))
        rows = cur.fetchall()
        results = []
        for r in rows:
            results.append({
                "id": r[0],
                "event_id": r[1],
                "storage_path": r[2],
                "payload": json.loads(r[3] or "{}"),
                "attempts": r[4],
                "status": r[5],
                "created_at": r[6],
                "last_error": r[7],
            })
        return results

    def mark_sent(self, id: int) -> None:
        cur = self.conn.cursor()
        cur.execute("DELETE FROM local_jobs WHERE id=?", (id,))
        self.conn.commit()

    def mark_failed(self, id: int, error: str) -> None:
        cur = self.conn.cursor()
        cur.execute("UPDATE local_jobs SET attempts = attempts + 1, last_error = ? WHERE id=?", (error, id))
        self.conn.commit()

    def count_pending(self) -> int:
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(1) FROM local_jobs WHERE status='pending'")
        r = cur.fetchone()
        return int(r[0]) if r else 0

    def prune(self, max_entries: int = 1000, ttl_seconds: int = 7 * 24 * 3600) -> None:
        # remove entries whose file is gone or older than ttl; ensure max_entries
        cur = self.conn.cursor()
        cur.execute("SELECT id, storage_path, created_at FROM local_jobs ORDER BY created_at ASC")
        rows = cur.fetchall()
        import os
        import time

        now_ts = time.time()
        to_delete = []
        for r in rows:
            idx, path, created_at = r[0], r[1], r[2]
            try:
                if not os.path.exists(path):
                    to_delete.append(idx)
                    continue
                # parse created_at isoformat to timestamp
                ts = datetime.fromisoformat(created_at).timestamp()
                if now_ts - ts > ttl_seconds:
                    to_delete.append(idx)
            except Exception:
                continue

        for tid in to_delete:
            cur.execute("DELETE FROM local_jobs WHERE id=?", (tid,))

        # enforce max_entries
        cur.execute("SELECT COUNT(1) FROM local_jobs WHERE status='pending'")
        count = cur.fetchone()[0]
        if count > max_entries:
            # delete oldest extras
            to_remove = count - max_entries
            cur.execute("DELETE FROM local_jobs WHERE id IN (SELECT id FROM local_jobs WHERE status='pending' ORDER BY created_at ASC LIMIT ?)", (to_remove,))

        self.conn.commit()
