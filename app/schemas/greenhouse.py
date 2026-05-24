from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class GreenhouseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class GreenhouseCreate(GreenhouseBase):
    pass


class GreenhouseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    location: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class GreenhouseResponse(GreenhouseBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True