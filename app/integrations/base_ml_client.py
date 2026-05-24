from __future__ import annotations

import time
import random
import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, reset_seconds: int = 60):
        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self.failures = 0
        self.open_until = 0

    def record_success(self):
        self.failures = 0
        self.open_until = 0

    def record_failure(self):
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.open_until = time.time() + self.reset_seconds

    def is_open(self) -> bool:
        if self.open_until and time.time() < self.open_until:
            return True
        if self.open_until and time.time() >= self.open_until:
            # reset
            self.failures = 0
            self.open_until = 0
            return False
        return False


class BaseMLClient:
    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3, cb: Optional[CircuitBreaker] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.cb = cb or CircuitBreaker()

    def post(self, path: str, json: Dict[str, Any]) -> Dict[str, Any]:
        if self.cb.is_open():
            raise RuntimeError("circuit_open")

        backoff = 1.0
        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    r = client.post(f"{self.base_url}/{path.lstrip('/')}", json=json)
                    r.raise_for_status()
                    self.cb.record_success()
                    return r.json()
            except Exception as e:
                self.cb.record_failure()
                logger.warning("ML client request failed (attempt %s): %s", attempt, e)
                if attempt == self.max_retries:
                    raise
                sleep_time = backoff + random.uniform(0, 0.5)
                time.sleep(sleep_time)
                backoff = min(backoff * 2, 60)
