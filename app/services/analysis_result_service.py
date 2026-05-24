from typing import Optional
from uuid import UUID

from app.repositories.analysis_result_repository import AnalysisResultRepository
from app.schemas.analysis_result import AnalysisResultCreate, AnalysisResultUpdate, AnalysisResultRead
import logging

logger = logging.getLogger(__name__)


class AnalysisResultService:
    def __init__(self, repository: Optional[AnalysisResultRepository] = None) -> None:
        self.repository = repository or AnalysisResultRepository()

    def create(self, result: AnalysisResultCreate) -> AnalysisResultRead:
        """Create analysis result, tracking source job."""
        created = self.repository.create(result)
        if created:
            logger.info("analysis_result.created: id=%s source_job_id=%s", created.id, created.source_job_id)
        return created

    def get_by_id(self, id: UUID) -> Optional[AnalysisResultRead]:
        return self.repository.get_by_id(id)

    def get_by_event_id(self, event_id: UUID) -> Optional[AnalysisResultRead]:
        return self.repository.get_by_event_id(event_id)

    def get_all(self, limit: int = 100, offset: int = 0) -> list[AnalysisResultRead]:
        return self.repository.get_all(limit, offset)

    def update(self, id: UUID, data: AnalysisResultUpdate) -> Optional[AnalysisResultRead]:
        return self.repository.update(id, data)
