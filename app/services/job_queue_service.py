from __future__ import annotations

from typing import Optional
from uuid import UUID

from app.repositories.job_queue_repository import JobQueueRepository
from app.repositories.dead_letter_repository import DeadLetterRepository
from app.schemas.job import JobCreate, JobRead
import logging

logger = logging.getLogger(__name__)


class JobQueueService:
    def __init__(self, repository: Optional[JobQueueRepository] = None, 
                 dead_letter_repo: Optional[DeadLetterRepository] = None) -> None:
        self.repository = repository or JobQueueRepository()
        self.dead_letter_repo = dead_letter_repo or DeadLetterRepository()

    def enqueue(self, job: JobCreate) -> JobRead:
        """Enqueue job for processing."""
        created = self.repository.create(job)
        logger.info("job.queued: job_id=%s event_id=%s", getattr(created, "id", None), getattr(created, "event_id", None))
        return created

    def create_or_get(self, job: JobCreate) -> JobRead:
        """Create job or return existing (idempotency)."""
        key = getattr(job, "idempotency_key", None)
        if key:
            existing = self.repository.get_by_idempotency_key(key)
            if existing:
                logger.info("job.create.idempotent: idempotency_key=%s existing_job_id=%s", key, existing.id)
                return existing

        try:
            created = self.repository.create(job)
            logger.info("job.created: job_id=%s idempotency_key=%s", getattr(created, "id", None), key)
            return created
        except Exception as e:
            if key:
                existing = self.repository.get_by_idempotency_key(key)
                if existing:
                    logger.info("job.create_conflict_resolved: idempotency_key=%s existing_job_id=%s", key, existing.id)
                    return existing
            raise

    def move_to_dead_letter(self, job_id: UUID, last_error: str):
        """Move job to dead letter after max retries."""
        response = self.repository.move_to_dead_letter(job_id, last_error)
        return response

    def get_pending(self, limit: int = 50):
        """Get pending jobs (simple select, not atomic)."""
        return self.repository.get_pending(limit)

    def fetch_and_lock_pending(self, limit: int = 10, worker_id: str = "worker"):
        """Atomically fetch and lock pending jobs for processing."""
        return self.repository.fetch_and_lock_pending(limit, worker_id)

    def count_pending(self) -> int:
        """Count pending jobs."""
        return self.repository.count_pending()

    def update(self, id: UUID, data: dict) -> JobRead:
        """Update job fields (status, pipeline_stage, final_decision, last_error, etc.)."""
        return self.repository.update(id, data)

    def get_by_id(self, id: UUID) -> Optional[JobRead]:
        """Get job by ID."""
        return self.repository.get_by_id(id)

    def get_by_idempotency_key(self, key: str) -> Optional[JobRead]:
        """Get job by idempotency key."""
        return self.repository.get_by_idempotency_key(key)
