from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class JobBase(BaseModel):
    event_id: Optional[UUID] = None
    storage_path: str
    idempotency_key: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    status: str = Field("pending", min_length=1)
    # Pipeline tracking fields (new)
    pipeline_stage: Optional[str] = None
    pipeline_status: Optional[str] = None
    heavy_detection_status: Optional[str] = None
    final_decision: Optional[str] = None
    last_error: Optional[str] = None
    notification_sent_at: Optional[datetime] = None


class JobCreate(JobBase):
    pass


class JobRead(JobBase):
    id: UUID
    attempts: int
    next_run_at: Optional[datetime] = None
    locked_at: Optional[datetime] = None
    locked_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
