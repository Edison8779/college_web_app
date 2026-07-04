from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    message: str
    is_read: bool
    type: str
    created_at: datetime


class DeviceTokenRegister(BaseModel):
    token: str = Field(min_length=1, max_length=500)
    device_type: str = Field(default="web", max_length=20)


class DeviceTokenUnregister(BaseModel):
    token: str
