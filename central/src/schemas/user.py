from datetime import datetime
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    email: EmailStr
    role: Literal["user", "admin"] = "user"
    phone: Optional[str] = Field(None, max_length=50)
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=256)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    role: Optional[Literal["user", "admin"]] = None
    phone: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class UserRead(UserBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True