from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class MockMarketOrderSummary(BaseModel):
    eve_type_id: int
    item_name: str
    group_name: str
    category_name: str
    volume_m3: Decimal = Field(..., gt=0)
    packaged_volume_m3: Decimal = Field(..., gt=0)
    buy_price_max: Decimal = Field(..., gt=0)
    sell_price_min: Decimal = Field(..., gt=0)
    buy_volume: int = Field(..., ge=0)
    sell_volume: int = Field(..., ge=0)
    daily_volume_estimate: Decimal | None = Field(default=None, ge=0)


class MockMarketStation(BaseModel):
    eve_location_id: int
    name: str
    system_name: str
    station_type: str
    is_trade_hub: bool
    region: MockRegionBatch | None = None
    order_summaries: list[MockMarketOrderSummary]


class MockRegionBatch(BaseModel):
    eve_region_id: int
    name: str


class MockMarketBatch(BaseModel):
    source: str
    snapshot_at: datetime
    notes: str
    region: MockRegionBatch
    stations: list[MockMarketStation]
