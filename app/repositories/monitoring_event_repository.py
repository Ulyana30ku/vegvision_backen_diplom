from typing import Optional
from uuid import UUID

from app.db.supabase_client import supabase
from app.db.pg_client import insert_row
from app.schemas.monitoring_event import MonitoringEventCreate, MonitoringEventUpdate, MonitoringEventRead


class MonitoringEventRepository:
    def create(self, event: MonitoringEventCreate) -> MonitoringEventRead:
        """Create a new monitoring event."""
        payload = event if isinstance(event, dict) else event.model_dump(mode="json")
        try:
            response = supabase.table("monitoring_events").insert(payload).execute()
            if response.data:
                return MonitoringEventRead(**response.data[0])
        except Exception:
            inserted = insert_row("monitoring_events", payload, json_columns={"details"})
            return MonitoringEventRead(**inserted)
        return None

    def get_by_id(self, id: UUID) -> Optional[MonitoringEventRead]:
        """Get monitoring event by ID."""
        response = supabase.table("monitoring_events").select("*").eq("id", str(id)).execute()
        return MonitoringEventRead(**response.data[0]) if response.data else None

    def get_all(
        self,
        camera_id: Optional[UUID] = None,
        sector_id: Optional[UUID] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MonitoringEventRead]:
        """Get all monitoring events with optional filters."""
        query = supabase.table("monitoring_events").select("*")

        if camera_id:
            query = query.eq("camera_id", str(camera_id))
        if sector_id:
            query = query.eq("sector_id", str(sector_id))
        if status:
            query = query.eq("status", status)

        response = query.range(offset, offset + limit - 1).execute()
        return [MonitoringEventRead(**item) for item in response.data] if response.data else []

    def update(self, id: UUID, data: MonitoringEventUpdate) -> Optional[MonitoringEventRead]:
        """Update a monitoring event."""
        update_data = data.model_dump(exclude_unset=True)
        response = supabase.table("monitoring_events").update(update_data).eq("id", str(id)).execute()
        return MonitoringEventRead(**response.data[0]) if response.data else None
