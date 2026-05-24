from typing import Optional
from uuid import UUID

from app.repositories.monitoring_event_repository import MonitoringEventRepository
from app.schemas.monitoring_event import MonitoringEventCreate, MonitoringEventUpdate, MonitoringEventRead


class MonitoringEventService:
    def __init__(self, repository: Optional[MonitoringEventRepository] = None) -> None:
        self.repository = repository or MonitoringEventRepository()

    def create(self, event: MonitoringEventCreate) -> MonitoringEventRead:
        return self.repository.create(event)

    def get_by_id(self, id: UUID) -> Optional[MonitoringEventRead]:
        return self.repository.get_by_id(id)

    def get_all(
        self,
        camera_id: Optional[UUID] = None,
        sector_id: Optional[UUID] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MonitoringEventRead]:
        return self.repository.get_all(camera_id, sector_id, status, limit, offset)

    def update(self, id: UUID, data: MonitoringEventUpdate) -> Optional[MonitoringEventRead]:
        return self.repository.update(id, data)
