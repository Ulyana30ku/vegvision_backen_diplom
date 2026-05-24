from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.schemas.monitoring_event import MonitoringEventCreate, MonitoringEventUpdate, MonitoringEventRead
from app.services.monitoring_event_service import MonitoringEventService

router = APIRouter(prefix="/monitoring-events", tags=["Monitoring Events"])
service = MonitoringEventService()


@router.post("/", response_model=MonitoringEventRead)
def create_monitoring_event(event: MonitoringEventCreate):
    try:
        return service.create(event)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[MonitoringEventRead])
def get_monitoring_events(
    camera_id: UUID = None,
    sector_id: UUID = None,
    status: str = None,
    limit: int = 100,
    offset: int = 0,
):
    try:
        return service.get_all(camera_id, sector_id, status, limit, offset)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{id}", response_model=MonitoringEventRead)
def get_monitoring_event(id: UUID):
    try:
        event = service.get_by_id(id)
        if not event:
            raise HTTPException(status_code=404, detail="Monitoring event not found")
        return event
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id}", response_model=MonitoringEventRead)
def update_monitoring_event(id: UUID, data: MonitoringEventUpdate):
    try:
        event = service.update(id, data)
        if not event:
            raise HTTPException(status_code=404, detail="Monitoring event not found")
        return event
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))
