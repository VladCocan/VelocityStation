from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


ProviderName = Literal["mock", "esi"]


class IngestMarketRequest(BaseModel):
    provider: ProviderName | None = None
    seed: int = Field(default=7, ge=0, le=999_999)
    item_type_ids: list[int] | None = None


class SnapshotSummaryRow(BaseModel):
    station_name: str
    system_name: str
    item_name: str
    buy_price_max: Decimal | None
    sell_price_min: Decimal | None
    spread_percent: Decimal | None
    buy_volume: int
    sell_volume: int
    daily_volume_estimate: Decimal | None = None


class IngestMarketResponse(BaseModel):
    snapshot_id: int
    source: str
    region_name: str
    snapshot_at: datetime
    stations_ingested: int
    item_types_ingested: int
    summaries_ingested: int


class LatestSnapshotResponse(BaseModel):
    snapshot_id: int
    source: str
    region_name: str | None
    snapshot_at: datetime
    notes: str | None
    summary_count: int
    summaries: list[SnapshotSummaryRow]


class MarketListQuery(BaseModel):
    search: str | None = None
    limit: int = Field(default=20, ge=1, le=100)


class RegionRow(BaseModel):
    id: int
    eve_region_id: int
    name: str


class ItemTypeRow(BaseModel):
    id: int
    eve_type_id: int
    name: str
    group_name: str | None
    category_name: str | None


class RegionListResponse(BaseModel):
    total: int
    items: list[RegionRow]


class ItemListResponse(BaseModel):
    total: int
    items: list[ItemTypeRow]
