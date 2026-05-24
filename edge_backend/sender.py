import time
import logging
import random
import httpx
from typing import Optional

from .queue.local_queue import LocalQueue

logger = logging.getLogger(__name__)


class EdgeSender:
    def __init__(self, central_url: str, queue: Optional[LocalQueue] = None):
        self.central_url = central_url.rstrip("/")
        self.queue = queue or LocalQueue()
        self._running = False
        self._iterations = 0

    def start(self):
        self._running = True
        while self._running:
            # periodic maintenance
            if self._iterations % 20 == 0:
                try:
                    self.queue.prune()
                except Exception:
                    pass

            items = self.queue.get_pending(limit=10)
            if not items:
                time.sleep(1)
                continue

            for item in items:
                try:
                    self._send_item(item)
                except Exception as e:
                    logger.exception("Failed send item %s: %s", item.get("id"), e)
                    self.queue.mark_failed(item.get("id"), str(e))
            time.sleep(0.5)
            self._iterations += 1

    def stop(self):
        self._running = False

    def _send_item(self, item: dict):
        url = f"{self.central_url}/edge/ingest"
        payload = {
            "storage_path": item.get("storage_path"),
            "camera_id": item.get("payload", {}).get("camera_id") or item.get("event_id"),
            "sector_id": item.get("payload", {}).get("sector_id"),
            "metadata": item.get("payload", {}),
        }

        backoff = 1
        max_attempts = 5
        for attempt in range(1, max_attempts + 1):
            try:
                with httpx.Client(timeout=10.0) as client:
                    r = client.post(url, json=payload)
                    r.raise_for_status()
                    # success -> remove local item
                    self.queue.mark_sent(item.get("id"))
                    return
            except httpx.RequestError as e:
                logger.warning("Network error sending to central (attempt %s): %s", attempt, e)
            except httpx.HTTPStatusError as e:
                logger.warning("Central responded %s for item %s", e.response.status_code, item.get("id"))

            sleep_time = backoff + random.uniform(0, 0.5)
            time.sleep(sleep_time)
            backoff = min(backoff * 2, 60)

        raise RuntimeError("Max attempts reached sending item to central")
