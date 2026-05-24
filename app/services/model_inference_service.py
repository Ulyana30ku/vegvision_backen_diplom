from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.repositories.model_inference_repository import ModelInferenceRepository
import logging

logger = logging.getLogger(__name__)


class ModelInferenceService:
    def __init__(self, repository: Optional[ModelInferenceRepository] = None):
        self.repository = repository or ModelInferenceRepository()

    def log_inference(self, job_id: UUID, model_name: str, model_type: str, status: str, 
                     response_payload: dict = None, error_message: str = None, latency_ms: int = None,
                     event_id: UUID = None):
        """Log model inference result."""
        record = {
            "job_id": str(job_id),
            "event_id": str(event_id) if event_id else None,
            "model_name": model_name,
            "model_type": model_type,
            "status": status,
            "started_at": datetime.utcnow().isoformat(),
            "finished_at": datetime.utcnow().isoformat() if status in ["success", "failed", "timeout"] else None,
            "response_payload": response_payload,
            "error_message": error_message,
            "latency_ms": latency_ms,
        }
        created = self.repository.create(record)
        if created:
            logger.info("model_inference.logged: job_id=%s model=%s status=%s latency=%s", 
                       job_id, model_name, status, latency_ms)
        return created

    def get_for_job(self, job_id: UUID) -> List[dict]:
        """Get all inference results for a job."""
        return self.repository.list_for_job(job_id)

    def exists(self, job_id: UUID, model_name: str) -> bool:
        """Check if inference result exists."""
        return self.repository.exists(job_id, model_name)

    def get_by_id(self, id: UUID) -> Optional[dict]:
        """Get inference result by ID."""
        return self.repository.get_by_id(id)
