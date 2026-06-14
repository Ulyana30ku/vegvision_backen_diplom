from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DetectionBase(BaseModel):
    camera_id: UUID
    ml_1_result: Optional[Dict[str, Any]] = None
    ml_2_result: Optional[Dict[str, Any]] = None
    ml_3_result: Optional[Dict[str, Any]] = None
    final_diagnosis: Optional[str] = Field(None, min_length=1, max_length=255)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    image_path: Optional[str] = Field(None, min_length=1, max_length=500)
    status: str = Field("processing", min_length=1, max_length=50)


class DetectionCreate(DetectionBase):
    timestamp: datetime


class DetectionUpdate(BaseModel):
    ml_1_result: Optional[Dict[str, Any]] = None
    ml_2_result: Optional[Dict[str, Any]] = None
    ml_3_result: Optional[Dict[str, Any]] = None
    final_diagnosis: Optional[str] = Field(None, min_length=1, max_length=255)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    image_path: Optional[str] = Field(None, min_length=1, max_length=500)
    status: Optional[str] = Field(None, min_length=1, max_length=50)


class DetectionResponse(DetectionBase):
    id: UUID
    timestamp: datetime

    class Config:
        from_attributes = True