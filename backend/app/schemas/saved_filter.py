from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.schemas.watchlist import DEFAULT_SCOPE_TYPE


class OpportunityFilterPayload(BaseModel):
    item_name: str | None = Field(default=None, max_length=255)
    source_station_name: str | None = Field(default=None, max_length=255)
    destination_station_name: str | None = Field(default=None, max_length=255)
    min_estimated_profit: Decimal | None = Field(default=None, ge=0)
    min_margin_percent: Decimal | None = None
    limit: int = Field(default=10, ge=1, le=100)

    @field_validator("item_name", "source_station_name", "destination_station_name", mode="before")
    @classmethod
    def empty_string_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class SavedFilterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    scope_type: str = Field(default=DEFAULT_SCOPE_TYPE, min_length=1, max_length=50)
    filter_json: OpportunityFilterPayload


class SavedFilterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    scope_type: str | None = Field(default=None, min_length=1, max_length=50)
    filter_json: OpportunityFilterPayload | None = None


class SavedFilterResponse(BaseModel):
    id: int
    name: str
    scope_type: str
    filter_json: OpportunityFilterPayload
    created_at: datetime
    updated_at: datetime


class SavedFilterListResponse(BaseModel):
    total: int
    items: list[SavedFilterResponse]