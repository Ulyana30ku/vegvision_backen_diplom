from typing import Optional, List
from uuid import UUID
from src.db.supabase_client import supabase
from src.schemas.model_inference import ModelInferenceCreate, ModelInferenceRead
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ModelInferenceRepository:
    TABLE = "model_inference_results"

    def create(self, payload: dict) -> dict:

        payload = payload.copy()
        payload.setdefault("created_at", datetime.utcnow().isoformat())

        job_id = payload.get("job_id")
        model_name = payload.get("model_name")
        if job_id and model_name and self.exists(job_id, model_name):
            update_data = {k: v for k, v in payload.items() if k not in ("job_id", "model_name")}
            resp = supabase.table(self.TABLE).update(update_data).eq("job_id", str(job_id)).eq("model_name", model_name).execute()
            if resp.data:
                logger.info("model_inference.updated: job_id=%s model=%s", job_id, model_name)
                return resp.data[0]
            return None

        resp = supabase.table(self.TABLE).insert(payload).execute()
        if resp.data:
            logger.info("model_inference.logged: job_id=%s model=%s status=%s latency_ms=%s",
                       payload.get("job_id"), payload.get("model_name"), payload.get("status"), payload.get("latency_ms"))
            return resp.data[0]
        return None

    def exists(self, job_id: UUID, model_name: str) -> bool:

        resp = supabase.table(self.TABLE).select("id").eq("job_id", str(job_id)).eq("model_name", model_name).limit(1).execute()
        return bool(resp.data)

    def list_for_job(self, job_id: UUID) -> List[dict]:

        resp = supabase.table(self.TABLE).select("*").eq("job_id", str(job_id)).execute()
        return resp.data or []

    def get_by_id(self, id: UUID) -> Optional[dict]:

        resp = supabase.table(self.TABLE).select("*").eq("id", str(id)).execute()
        return resp.data[0] if resp.data else None
