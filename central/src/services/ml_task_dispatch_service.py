from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from src.integrations.ml_client import MLClient
from src.schemas.analysis_result import AnalysisResultCreate
from src.schemas.ml_result import MLResultCreate
from src.schemas.monitoring_event import MonitoringEventUpdate
from src.services.analysis_result_service import AnalysisResultService
from src.services.ml_result_service import MLResultService
from src.services.monitoring_event_service import MonitoringEventService

logger = logging.getLogger(__name__)


@dataclass
class MLTask:
    event_id: UUID
    image_path: str
    model_name: str = "hyperspectral-default"


class MLTaskDispatchService:
    def __init__(
        self,
        ml_service_url: str,
        queue_maxsize: int = 32,
        retry_limit: int = 2,
        timeout_seconds: int = 20,
    ) -> None:
        self.retry_limit = retry_limit
        self.timeout_seconds = timeout_seconds
        self.queue: queue.Queue[MLTask] = queue.Queue(maxsize=queue_maxsize)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self._ml_client = MLClient(ml_service_url=ml_service_url, timeout_seconds=timeout_seconds)
        self._monitoring_service = MonitoringEventService()
        self._analysis_service = AnalysisResultService()
        self._ml_result_service = MLResultService()

        self.dropped_tasks = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="ml-task-dispatch")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def submit_task(self, task: MLTask) -> bool:
        try:
            self.queue.put_nowait(task)
            return True
        except queue.Full:
            self.dropped_tasks += 1
            logger.warning("ML queue is full, dropping task for event_id=%s", task.event_id)
            return False

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                task = self.queue.get(timeout=0.5)
            except queue.Empty:
                continue

            try:
                self._process_with_retries(task)
            finally:
                self.queue.task_done()

    def _process_with_retries(self, task: MLTask) -> None:
        attempt = 0
        while attempt <= self.retry_limit:
            try:
                payload = self._ml_client.analyze_image(
                    storage_path=task.image_path,
                    event_id=str(task.event_id),
                )

                diagnosis = payload.get("final_diagnosis") or "unknown"
                confidence = payload.get("confidence")

                analysis = self._analysis_service.create(
                    AnalysisResultCreate(
                        event_id=task.event_id,
                        final_diagnosis=diagnosis,
                        confidence=confidence,
                        infected_area_mask_path=payload.get("infected_area_mask_path"),
                        visualization_path=payload.get("visualization_path"),
                        status="completed",
                    )
                )

                self._ml_result_service.create(
                    MLResultCreate(
                        analysis_result_id=analysis.id,
                        model_name=task.model_name,
                        result_payload=payload,
                        confidence=confidence,
                    )
                )

                self._monitoring_service.update(
                    task.event_id,
                    MonitoringEventUpdate(
                        status="processed",
                        confidence=confidence,
                        details={
                            "image_path": task.image_path,
                            "ml_status": "success",
                        },
                    ),
                )
                return
            except Exception as exc:
                attempt += 1
                logger.exception("ML task failed for event_id=%s, attempt=%s", task.event_id, attempt)
                if attempt > self.retry_limit:
                    self._mark_failed(task, str(exc))
                    return
                time.sleep(min(2 * attempt, 5))

    def _mark_failed(self, task: MLTask, reason: str) -> None:
        self._monitoring_service.update(
            task.event_id,
            MonitoringEventUpdate(
                status="failed",
                details={
                    "image_path": task.image_path,
                    "ml_status": "failed",
                    "error": reason,
                },
            ),
        )
