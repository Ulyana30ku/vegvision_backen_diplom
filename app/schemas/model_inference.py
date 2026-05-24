from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ModelInferenceBase(BaseModel):
    job_id: UUID
    event_id: Optional[UUID] = None
    model_name: str = Field(..., min_length=1, max_length=100)
    model_type: Optional[str] = Field(None, description="detector|segmentation|classifier")
    status: str = Field(..., description="started|success|failed|timeout")
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    latency_ms: Optional[int] = None
    response_payload: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class ModelInferenceCreate(ModelInferenceBase):
    pass


class ModelInferenceRead(ModelInferenceBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class DeadLetterJobBase(BaseModel):
    original_job_id: Optional[UUID] = None
    idempotency_key: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    last_error: str
    attempts: int = 0


class DeadLetterJobCreate(DeadLetterJobBase):
    pass


class DeadLetterJobRead(DeadLetterJobBase):
    id: UUID
    created_at: datetime
    failed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
