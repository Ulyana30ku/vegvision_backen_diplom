import logging
import time
import random
from datetime import datetime, timedelta
from typing import Optional
import socket
import os

from app.services.job_queue_service import JobQueueService
from app.services.inference_orchestrator_service import InferenceOrchestratorService
from app.services.analysis_result_service import AnalysisResultService
from app.services.ml_result_service import MLResultService
from app.services.monitoring_event_service import MonitoringEventService
from app.schemas.analysis_result import AnalysisResultCreate
from app.schemas.ml_result import MLResultCreate

logger = logging.getLogger(__name__)


class AnalysisWorker:
    def __init__(self, ml_service_url: str, poll_interval: float = 2.0, max_attempts: int = 5):
        self.job_service = JobQueueService()
        self.orchestrator = InferenceOrchestratorService()
        self.analysis_service = AnalysisResultService()
        self.ml_result_service = MLResultService()
        self.monitoring_service = MonitoringEventService()
        self.poll_interval = poll_interval
        self.max_attempts = max_attempts
        self._running = False
        self.worker_id = f"{socket.gethostname()}:{os.getpid()}"

    def start(self):
        """Start worker loop (poll for pending jobs, process, retry logic)."""
        self._running = True
        while self._running:
            try:
                jobs = self.job_service.fetch_and_lock_pending(limit=10, worker_id=self.worker_id)
                if not jobs:
                    time.sleep(self.poll_interval)
                    continue

                for job in jobs:
                    try:
                        logger.info("job.picked: job_id=%s worker=%s", getattr(job, 'id', None), self.worker_id)
                        self._process_job(job)
                    except Exception as e:
                        logger.exception("Error processing job %s: %s", getattr(job, 'id', None), e)
            except Exception:
                logger.exception("Unexpected error in AnalysisWorker loop")
                time.sleep(self.poll_interval)

    def stop(self):
        """Stop worker gracefully."""
        self._running = False

    def _process_job(self, job):
        """Process a single job: delegate to orchestrator, update pipeline, handle retries."""
        try:
            # Mark as processing with updated_at
            self.job_service.update(job.id, {
                "status": "processing",
                "updated_at": datetime.utcnow().isoformat()
            })

            # Delegate orchestration to orchestrator service
            orchestration_result = self.orchestrator.orchestrate(job)
            final = orchestration_result.get("final")

            # Update job pipeline based on orchestrator result
            update_fields = {
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }

            if final == "rejected_or_no_issue":
                update_fields.update({
                    "pipeline_stage": "heavy_detection",
                    "pipeline_status": "completed",
                    "final_decision": "rejected_or_no_issue",
                    "heavy_detection_status": "negative"
                })
                logger.info("job.completed.no_issue: job_id=%s", job.id)
            elif final == "full_analysis_ready":
                update_fields.update({
                    "pipeline_stage": "complete",
                    "pipeline_status": "completed",
                    "final_decision": "full_analysis_ready",
                    "notification_sent_at": datetime.utcnow().isoformat()
                })
                logger.info("job.completed.analysis_ready: job_id=%s", job.id)
            elif final == "suspicious_frame_only":
                update_fields.update({
                    "pipeline_stage": "fallback",
                    "pipeline_status": "fallback_sent",
                    "final_decision": "suspicious_frame_only",
                    "notification_sent_at": datetime.utcnow().isoformat()
                })
                logger.info("job.completed.fallback: job_id=%s", job.id)
            else:
                update_fields.update({
                    "pipeline_stage": "unknown",
                    "pipeline_status": "completed",
                    "final_decision": str(final)
                })
                logger.warning("job.completed.unknown_result: job_id=%s final=%s", job.id, final)

            self.job_service.update(job.id, update_fields)

        except Exception as e:
            # Retry logic: exponential backoff + jitter
            attempts = getattr(job, "attempts", 0) + 1
            logger.error("job.processing_error: job_id=%s attempts=%s error=%s", job.id, attempts, str(e))

            if attempts >= self.max_attempts:
                logger.exception("Job %s failed after %s attempts, moving to dead letter", job.id, attempts)
                # Move to dead letter for later inspection
                try:
                    self.job_service.move_to_dead_letter(
                        job.id, 
                        str(e)
                    )
                except Exception as dl_error:
                    logger.exception("Failed to move job to dead letter: %s", dl_error)
                    # Fallback: mark as failed with error
                    self.job_service.update(job.id, {
                        "status": "failed",
                        "attempts": attempts,
                        "last_error": str(e),
                        "updated_at": datetime.utcnow().isoformat()
                    })
            else:
                # Schedule retry with exponential backoff + jitter
                backoff = min(60, (2 ** attempts) + random.uniform(0, 1))
                next_run = datetime.utcnow() + timedelta(seconds=backoff)
                self.job_service.update(job.id, {
                    "status": "pending",
                    "attempts": attempts,
                    "next_run_at": next_run.isoformat(),
                    "last_error": str(e),
                    "updated_at": datetime.utcnow().isoformat()
                })
                logger.info("job.retry_scheduled: job_id=%s attempts=%s next_run=%s", job.id, attempts, next_run.isoformat())

