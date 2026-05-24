from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class CameraBase(BaseModel):
    greenhouse_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    rtsp_url: str = Field(..., min_length=1, max_length=500)
    status: str = Field("active", min_length=1, max_length=50)
    sector_id: Optional[UUID] = None


class CameraCreate(CameraBase):
    pass


class CameraUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    rtsp_url: Optional[str] = Field(None, min_length=1, max_length=500)
    status: Optional[str] = Field(None, min_length=1, max_length=50)
    sector_id: Optional[UUID] = None


class CameraResponse(CameraBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True