from typing import Optional
from uuid import UUID

from app.db.supabase_client import supabase
from app.schemas.analysis_result import AnalysisResultCreate, AnalysisResultUpdate, AnalysisResultRead


class AnalysisResultRepository:
    def create(self, result: AnalysisResultCreate) -> AnalysisResultRead:
        """Create a new analysis result."""
        payload = result if isinstance(result, dict) else result.model_dump(mode="json")
        # if source_job_id provided, try to find existing
        source_job_id = payload.get("source_job_id")
        if source_job_id:
            existing = self.get_by_source_job_id(source_job_id)
            if existing:
                return existing

        response = supabase.table("analysis_results").insert(payload).execute()
        return AnalysisResultRead(**response.data[0]) if response.data else None

    def get_by_id(self, id: UUID) -> Optional[AnalysisResultRead]:
        """Get analysis result by ID."""
        response = supabase.table("analysis_results").select("*").eq("id", str(id)).execute()
        return AnalysisResultRead(**response.data[0]) if response.data else None

    def get_by_event_id(self, event_id: UUID) -> Optional[AnalysisResultRead]:
        """Get analysis result by event ID."""
        response = supabase.table("analysis_results").select("*").eq("event_id", str(event_id)).execute()
        return AnalysisResultRead(**response.data[0]) if response.data else None

    def get_by_source_job_id(self, job_id: str) -> Optional[AnalysisResultRead]:
        response = supabase.table("analysis_results").select("*").eq("source_job_id", str(job_id)).execute()
        return AnalysisResultRead(**response.data[0]) if response.data else None

    def get_all(self, limit: int = 100, offset: int = 0) -> list[AnalysisResultRead]:
        """Get all analysis results."""
        response = supabase.table("analysis_results").select("*").range(offset, offset + limit - 1).execute()
        return [AnalysisResultRead(**item) for item in response.data] if response.data else []

    def update(self, id: UUID, data: AnalysisResultUpdate) -> Optional[AnalysisResultRead]:
        """Update an analysis result."""
        update_data = data.model_dump(exclude_unset=True)
        response = supabase.table("analysis_results").update(update_data).eq("id", str(id)).execute()
        return AnalysisResultRead(**response.data[0]) if response.data else None
