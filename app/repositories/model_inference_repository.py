from typing import Optional, List
from uuid import UUID
from app.db.supabase_client import supabase
from app.schemas.model_inference import ModelInferenceCreate, ModelInferenceRead
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ModelInferenceRepository:
    TABLE = "model_inference_results"

    def create(self, payload: dict) -> dict:
        """Create a new model inference result."""
        payload = payload.copy()
        payload.setdefault("created_at", datetime.utcnow().isoformat())
        resp = supabase.table(self.TABLE).insert(payload).execute()
        if resp.data:
            logger.info("model_inference.logged: job_id=%s model=%s status=%s latency_ms=%s", 
                       payload.get("job_id"), payload.get("model_name"), payload.get("status"), payload.get("latency_ms"))
            return resp.data[0]
        return None

    def exists(self, job_id: UUID, model_name: str) -> bool:
        """Check if inference result for this job and model exists."""
        resp = supabase.table(self.TABLE).select("id").eq("job_id", str(job_id)).eq("model_name", model_name).limit(1).execute()
        return bool(resp.data)

    def list_for_job(self, job_id: UUID) -> List[dict]:
        """Get all inference results for a job."""
        resp = supabase.table(self.TABLE).select("*").eq("job_id", str(job_id)).execute()
        return resp.data or []

    def get_by_id(self, id: UUID) -> Optional[dict]:
        """Get inference result by ID."""
        resp = supabase.table(self.TABLE).select("*").eq("id", str(id)).execute()
        return resp.data[0] if resp.data else None
