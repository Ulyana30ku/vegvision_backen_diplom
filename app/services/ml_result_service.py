from typing import Optional
from uuid import UUID

from app.repositories.ml_result_repository import MLResultRepository
from app.schemas.ml_result import MLResultCreate, MLResultRead
import logging

logger = logging.getLogger(__name__)


class MLResultService:
    def __init__(self, repository: Optional[MLResultRepository] = None) -> None:
        self.repository = repository or MLResultRepository()

    def create(self, result: MLResultCreate) -> MLResultRead:
        """Create ML result with status tracking."""
        created = self.repository.create(result)
        return created

    def get_by_id(self, id: UUID) -> Optional[MLResultRead]:
        return self.repository.get_by_id(id)

    def get_by_analysis_result_id(self, analysis_result_id: UUID) -> list[MLResultRead]:
        return self.repository.get_by_analysis_result_id(analysis_result_id)

    def get_all(self, limit: int = 100, offset: int = 0) -> list[MLResultRead]:
        return self.repository.get_all(limit, offset)
