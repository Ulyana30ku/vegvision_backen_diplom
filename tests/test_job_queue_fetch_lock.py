import uuid
from datetime import datetime

import pytest

from app.repositories.job_queue_repository import JobQueueRepository


class MockCursor:
    def __init__(self, rows, cols):
        self._rows = rows
        self._cols = cols
        self.description = [type('d', (), {'name': c}) for c in cols]

    def execute(self, sql, params=None):
        # no-op, rows already set
        return None

    def fetchall(self):
        return self._rows


class MockConn:
    def __init__(self, rows_list, cols):
        # rows_list: list of lists, each is rows for one call
        self._rows_list = rows_list
        self._cols = cols
        self._call = 0

    class _tx:
        def __init__(self, parent):
            self.parent = parent

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def transaction(self):
        return MockConn._tx(self)

    def cursor(self):
        rows = self._rows_list[self._call] if self._call < len(self._rows_list) else []
        self._call += 1
        return MockCursor(rows, self._cols)

    def close(self):
        return None


def test_fetch_and_lock_pending_single(monkeypatch):
    # Prepare a single row response
    id1 = uuid.uuid4()
    row = (
        str(id1),
        None,
        "raw/path.jpg",
        None,
        0,
        None,
        datetime.utcnow(),
        "pending",
        None,
        None,
    )
    cols = [
        "id",
        "event_id",
        "storage_path",
        "idempotency_key",
        "attempts",
        "next_run_at",
        "created_at",
        "status",
        "locked_at",
        "locked_by",
    ]

    mock_conn = MockConn([[row]], cols)

    monkeypatch.setattr("app.db.pg_client.get_connection", lambda: mock_conn)

    repo = JobQueueRepository()
    jobs = repo.fetch_and_lock_pending(limit=1, worker_id="test")
    assert len(jobs) == 1
    assert str(jobs[0].id) == str(id1)


def test_fetch_and_lock_pending_concurrent(monkeypatch):
    # First call returns one row, second call returns another
    id1 = uuid.uuid4()
    id2 = uuid.uuid4()
    row1 = (str(id1), None, "p1.jpg", None, 0, None, datetime.utcnow(), "pending", None, None)
    row2 = (str(id2), None, "p2.jpg", None, 0, None, datetime.utcnow(), "pending", None, None)
    cols = ["id", "event_id", "storage_path", "idempotency_key", "attempts", "next_run_at", "created_at", "status", "locked_at", "locked_by"]

    # simulate two separate fetches returning different rows
    mock_conn = MockConn([[row1], [row2]], cols)
    monkeypatch.setattr("app.db.pg_client.get_connection", lambda: mock_conn)

    repo = JobQueueRepository()
    jobs1 = repo.fetch_and_lock_pending(limit=1, worker_id="w1")
    jobs2 = repo.fetch_and_lock_pending(limit=1, worker_id="w2")

    assert len(jobs1) == 1 and len(jobs2) == 1
    assert str(jobs1[0].id) != str(jobs2[0].id)
