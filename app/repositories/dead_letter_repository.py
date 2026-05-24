from typing import Optional, List
from uuid import UUID
from app.db.supabase_client import supabase
from app.schemas.model_inference import DeadLetterJobCreate, DeadLetterJobRead
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DeadLetterRepository:
    TABLE = "dead_letter_jobs"

    def create(self, job_id: UUID, idempotency_key: Optional[str], payload: dict, last_error: str, attempts: int = 0) -> dict:
        """Move a failed job to dead letter."""
        record = {
            "original_job_id": str(job_id),
            "idempotency_key": idempotency_key,
            "payload": payload,
            "last_error": last_error,
            "attempts": attempts,
            "failed_at": datetime.utcnow().isoformat(),
        }
        resp = supabase.table(self.TABLE).insert(record).execute()
        if resp.data:
            logger.warning("dead_letter.stored: job_id=%s attempts=%s error=%s", job_id, attempts, last_error)
            return resp.data[0]
        return None

    def get_by_id(self, id: UUID) -> Optional[dict]:
        """Get dead letter record by ID."""
        resp = supabase.table(self.TABLE).select("*").eq("id", str(id)).execute()
        return resp.data[0] if resp.data else None

    def get_by_job_id(self, job_id: UUID) -> Optional[dict]:
        """Get dead letter record by original job ID."""
        resp = supabase.table(self.TABLE).select("*").eq("original_job_id", str(job_id)).execute()
        return resp.data[0] if resp.data else None

    def list_all(self, limit: int = 100, offset: int = 0) -> List[dict]:
        """List all dead letter jobs."""
        resp = supabase.table(self.TABLE).select("*").range(offset, offset + limit - 1).execute()
        return resp.data or []
