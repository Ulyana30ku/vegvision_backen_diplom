from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AnalysisResultBase(BaseModel):
    event_id: UUID
    source_job_id: Optional[UUID] = None
    final_diagnosis: str = Field(..., min_length=1, max_length=500)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    infected_area_mask_path: Optional[str] = Field(None, min_length=1, max_length=1000)
    visualization_path: Optional[str] = Field(None, min_length=1, max_length=1000)
    status: str = Field("completed", min_length=1, max_length=50)


class AnalysisResultCreate(AnalysisResultBase):
    pass


class AnalysisResultUpdate(BaseModel):
    final_diagnosis: Optional[str] = Field(None, min_length=1, max_length=500)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    infected_area_mask_path: Optional[str] = Field(None, min_length=1, max_length=1000)
    visualization_path: Optional[str] = Field(None, min_length=1, max_length=1000)
    status: Optional[str] = Field(None, min_length=1, max_length=50)


class AnalysisResultRead(AnalysisResultBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
