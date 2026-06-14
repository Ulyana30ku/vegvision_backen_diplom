from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MLResultBase(BaseModel):
    analysis_result_id: UUID
    source_job_id: Optional[UUID] = None
    model_name: str = Field(..., min_length=1, max_length=100)
    result_payload: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    # New fields from extended schema
    status: Optional[str] = Field(None, description="success|failed|timeout")
    error_message: Optional[str] = None
    latency_ms: Optional[int] = None


class MLResultCreate(MLResultBase):
    pass


class MLResultRead(MLResultBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
