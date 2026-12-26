import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: str
    title: str
    body: str
    data: dict[str, Any]
    read_at: datetime | None
    created_at: datetime


class UnreadCount(BaseModel):
    count: int


class PreferencesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email_enabled: bool
    sms_enabled: bool


class PreferencesUpdate(BaseModel):
    email_enabled: bool
    sms_enabled: bool
