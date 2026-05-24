from typing import Optional, List
from uuid import UUID

from app.repositories.dead_letter_repository import DeadLetterRepository
import logging

logger = logging.getLogger(__name__)


class DeadLetterService:
    def __init__(self, repository: Optional[DeadLetterRepository] = None):
        self.repository = repository or DeadLetterRepository()

    def store(self, job_id: UUID, idempotency_key: Optional[str], payload: dict, last_error: str, attempts: int = 0):
        """Store job to dead letter after max retries."""
        return self.repository.create(job_id, idempotency_key, payload, last_error, attempts)

    def get_by_id(self, id: UUID) -> Optional[dict]:
        """Get dead letter record by ID."""
        return self.repository.get_by_id(id)

    def get_by_job_id(self, job_id: UUID) -> Optional[dict]:
        """Get dead letter record for original job."""
        return self.repository.get_by_job_id(job_id)

    def list_all(self, limit: int = 100, offset: int = 0) -> List[dict]:
        """List all dead letter jobs."""
        return self.repository.list_all(limit, offset)
