from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MonitoringEventBase(BaseModel):
    camera_id: UUID
    sector_id: Optional[UUID] = None
    event_type: str = Field("detection", min_length=1, max_length=50)
    status: str = Field("new", min_length=1, max_length=50)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    details: Optional[Dict[str, Any]] = None


class MonitoringEventCreate(MonitoringEventBase):
    detected_at: datetime


class MonitoringEventUpdate(BaseModel):
    event_type: Optional[str] = Field(None, min_length=1, max_length=50)
    status: Optional[str] = Field(None, min_length=1, max_length=50)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    details: Optional[Dict[str, Any]] = None


class MonitoringEventRead(MonitoringEventBase):
    id: UUID
    detected_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True
