from datetime import datetime
from typing import Any, Dict, Optional, List, Union
from uuid import UUID

from pydantic import BaseModel, Field


class ModelSummaryItem(BaseModel):
    model_name: str
    prediction: Optional[str] = None
    confidence: Optional[float] = None


class AnalysisPayload(BaseModel):
    event_id: Optional[UUID] = None
    analysis_result_id: Optional[UUID] = None
    final_diagnosis: Optional[str] = None
    confidence: Optional[float] = None
    damaged_area_percent: Optional[float] = None
    result_label: Optional[str] = None
    result_text: Optional[str] = None
    models_summary: Optional[List[ModelSummaryItem]] = None


class NotificationBase(BaseModel):
    user_id: Optional[UUID] = None
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    body: Optional[str] = Field(None, min_length=1, max_length=5000)
    read_at: Optional[datetime] = None
    event_id: Optional[UUID] = None
    type: Optional[str] = Field(None, min_length=1, max_length=50)
    message: Optional[str] = Field(None, min_length=1, max_length=1000)
    status: Optional[str] = Field("pending", min_length=1, max_length=50)
    job_id: Optional[UUID] = None
    notification_type: Optional[str] = None
    # payload may be arbitrary dicts (legacy) or the structured AnalysisPayload
    payload: Optional[Union[Dict[str, Any], AnalysisPayload]] = None
    sent_at: Optional[datetime] = None
    delivery_error: Optional[str] = None


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(BaseModel):
    type: Optional[str] = Field(None, min_length=1, max_length=50)
    message: Optional[str] = Field(None, min_length=1, max_length=1000)
    status: Optional[str] = Field(None, min_length=1, max_length=50)
    job_id: Optional[UUID] = None
    notification_type: Optional[str] = None
    payload: Optional[Union[Dict[str, Any], AnalysisPayload]] = None
    sent_at: Optional[datetime] = None
    delivery_error: Optional[str] = None


class NotificationResponse(NotificationBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True