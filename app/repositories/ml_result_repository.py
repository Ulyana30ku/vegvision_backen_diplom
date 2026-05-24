from typing import Optional
from uuid import UUID

from app.db.supabase_client import supabase
from app.schemas.ml_result import MLResultCreate, MLResultRead
import logging

logger = logging.getLogger(__name__)


class MLResultRepository:
    def create(self, result: MLResultCreate) -> MLResultRead:
        """Create a new ML result."""
        payload = result if isinstance(result, dict) else result.model_dump(mode="json")
        # if source_job_id provided, try to find existing for same model
        source_job_id = payload.get("source_job_id")
        model_name = payload.get("model_name")
        if source_job_id and model_name:
            response = supabase.table("ml_results").select("*").eq("source_job_id", str(source_job_id)).eq("model_name", model_name).execute()
            if response.data:
                logger.info("ml_result.exists: source_job_id=%s model_name=%s", source_job_id, model_name)
                return MLResultRead(**response.data[0])

        response = supabase.table("ml_results").insert(payload).execute()
        logger.info("ml_result.created: source_job_id=%s model_name=%s status=%s", source_job_id, model_name, payload.get("status"))
        return MLResultRead(**response.data[0]) if response.data else None

    def get_by_id(self, id: UUID) -> Optional[MLResultRead]:
        """Get ML result by ID."""
        response = supabase.table("ml_results").select("*").eq("id", str(id)).execute()
        return MLResultRead(**response.data[0]) if response.data else None

    def get_by_analysis_result_id(self, analysis_result_id: UUID) -> list[MLResultRead]:
        """Get all ML results for a specific analysis result."""
        response = supabase.table("ml_results").select("*").eq("analysis_result_id", str(analysis_result_id)).execute()
        return [MLResultRead(**item) for item in response.data] if response.data else []

    def get_all(self, limit: int = 100, offset: int = 0) -> list[MLResultRead]:
        """Get all ML results."""
        response = supabase.table("ml_results").select("*").range(offset, offset + limit - 1).execute()
        return [MLResultRead(**item) for item in response.data] if response.data else []
