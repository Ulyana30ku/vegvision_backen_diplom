from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ImageAssetBase(BaseModel):
    event_id: UUID
    asset_type: Optional[str] = Field(None, min_length=1, max_length=100)
    storage_path: str = Field(..., min_length=1, max_length=1000)
    file_format: Optional[str] = Field(None, min_length=1, max_length=50)
    metadata: Optional[Dict[str, Any]] = None


class ImageAssetCreate(ImageAssetBase):
    captured_at: Optional[datetime] = None


class ImageAssetRead(ImageAssetBase):
    id: UUID
    captured_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
