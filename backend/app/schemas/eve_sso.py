from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class EveSsoConnectResponse(BaseModel):
    authorize_url: str
    provider: str = "eve-sso"


class LinkedCharacterResponse(BaseModel):
    id: int
    character_id: int
    character_name: str
    corporation_name: str | None
    scopes: list[str]
    access_token_expires_at: datetime | None
    is_active: bool
    created_at: datetime


class LinkedCharacterListResponse(BaseModel):
    total: int
    items: list[LinkedCharacterResponse]


class EveSsoRefreshStatusResponse(BaseModel):
    linked_character_id: int
    token_healthy: bool
    expires_at: datetime | None