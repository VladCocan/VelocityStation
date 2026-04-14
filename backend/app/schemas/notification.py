from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class NotificationPreferenceResponse(BaseModel):
    in_app_enabled: bool
    email_enabled: bool
    webhook_enabled: bool
    updated_at: datetime


class NotificationPreferenceUpdate(BaseModel):
    in_app_enabled: bool | None = None
    email_enabled: bool | None = None
    webhook_enabled: bool | None = None


class NotificationChannelCreate(BaseModel):
    channel_type: str = Field(pattern="^(email|webhook|in_app)$")
    destination: str


class NotificationChannelUpdate(BaseModel):
    destination: str | None = None
    is_enabled: bool | None = None


class NotificationChannelResponse(BaseModel):
    id: int
    channel_type: str
    destination: str
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class NotificationChannelListResponse(BaseModel):
    total: int
    items: list[NotificationChannelResponse]


class NotificationDeliveryResponse(BaseModel):
    id: int
    channel_type: str
    status: str
    attempt_count: int
    delivered_at: datetime | None
    last_error: str | None
    created_at: datetime


class NotificationDeliveryListResponse(BaseModel):
    total: int
    items: list[NotificationDeliveryResponse]


class NotificationProcessResponse(BaseModel):
    queued: int
    delivered: int
    failed: int