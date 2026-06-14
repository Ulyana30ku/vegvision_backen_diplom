import os
import time
import logging
import random
import base64
import httpx
from pathlib import Path
from typing import Optional

from .queue.local_queue import LocalQueue
from .integrations.supabase_edge_client import SupabaseEdgeClient

logger = logging.getLogger(__name__)


class EdgeSender:
    def __init__(self, central_url: str, queue: Optional[LocalQueue] = None):
        self.central_url = central_url.rstrip("/")
        self.queue = queue or LocalQueue()
        self.direct_supabase = os.getenv("EDGE_DIRECT_SUPABASE", "false").lower() == "true"
        self._running = False
        self._iterations = 0

    def start(self):
        logger.info("edge_sender.start: direct_supabase=%s central_url=%s", self.direct_supabase, self.central_url)
        self._running = True
        while self._running:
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
                    if self.direct_supabase:
                        self._ingest_direct_supabase(item)
                    else:
                        self._send_item(item)
                except Exception as e:
                    logger.exception("Failed send item %s: %s", item.get("id"), e)
                    self.queue.mark_failed(item.get("id"), str(e))
            time.sleep(0.5)
            self._iterations += 1

    def stop(self):
        self._running = False

    def _ingest_direct_supabase(self, item: dict):
        client = SupabaseEdgeClient()
        result = client.ingest_local_item(item)
        logger.info(
            "edge_sender.direct_supabase_ok: item_id=%s event_id=%s job_id=%s storage_path=%s",
            item.get("id"),
            result.get("event_id"),
            result.get("job_id"),
            result.get("storage_path"),
        )
        self.queue.mark_sent(item.get("id"))

    def _send_item(self, item: dict):
        url = f"{self.central_url}/edge/ingest"
        storage_path = item.get("storage_path")
        image_base64 = None
        if storage_path and Path(storage_path).exists() and Path(storage_path).is_file():
            image_base64 = base64.b64encode(Path(storage_path).read_bytes()).decode("utf-8")
        payload = {
            "storage_path": storage_path,
            "camera_id": item.get("payload", {}).get("camera_id") or item.get("event_id"),
            "sector_id": item.get("payload", {}).get("sector_id"),
            "metadata": item.get("payload", {}),
            "filename": Path(storage_path).name if storage_path else None,
            "image_base64": image_base64,
        }

        candidate_urls = [url]
        api_v1_url = f"{self.central_url}/api/v1/edge/ingest"
        if api_v1_url != url:
            candidate_urls.append(api_v1_url)

        backoff = 1
        max_attempts = 5
        for attempt in range(1, max_attempts + 1):
            last_error = None
            for candidate_url in candidate_urls:
                try:
                    with httpx.Client(timeout=10.0) as client:
                        r = client.post(candidate_url, json=payload)
                        if r.status_code == 404:
                            logger.warning("Central endpoint not found (attempt %s): %s", attempt, candidate_url)
                            last_error = RuntimeError(f"404 Not Found for {candidate_url}")
                            continue
                        r.raise_for_status()
                        logger.info("edge_sender.accepted: endpoint=%s status=%s item_id=%s", candidate_url, r.status_code, item.get("id"))
                        self.queue.mark_sent(item.get("id"))
                        return
                except httpx.RequestError as e:
                    logger.warning("Network error sending to central (attempt %s, url=%s): %s", attempt, candidate_url, e)
                    last_error = e
                except httpx.HTTPStatusError as e:
                    logger.warning("Central responded %s for item %s url=%s body=%s", e.response.status_code, item.get("id"), candidate_url, e.response.text[:500])
                    last_error = e

            sleep_time = backoff + random.uniform(0, 0.5)
            time.sleep(sleep_time)
            backoff = min(backoff * 2, 60)

        raise RuntimeError(f"Max attempts reached sending item to central. last_error={last_error}")
