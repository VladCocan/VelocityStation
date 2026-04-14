from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


DEFAULT_SCOPE_TYPE = "default"


class WatchlistItemCreate(BaseModel):
    item_type_id: int = Field(ge=1)
    notes: str | None = Field(default=None, max_length=500)


class WatchlistItemResponse(BaseModel):
    id: int
    item_type_id: int
    eve_type_id: int
    item_name: str
    group_name: str | None
    category_name: str | None
    notes: str | None
    created_at: datetime


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    scope_type: str = Field(default=DEFAULT_SCOPE_TYPE, min_length=1, max_length=50)


class WatchlistUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    scope_type: str | None = Field(default=None, min_length=1, max_length=50)


class WatchlistResponse(BaseModel):
    id: int
    name: str
    description: str | None
    scope_type: str
    created_at: datetime
    updated_at: datetime
    items: list[WatchlistItemResponse]


class WatchlistListResponse(BaseModel):
    total: int
    items: list[WatchlistResponse]