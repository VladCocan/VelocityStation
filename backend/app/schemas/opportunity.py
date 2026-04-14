from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class FeeAssumptions(BaseModel):
    broker_fee_percent: Decimal = Field(default=Decimal("1.50"), ge=0, le=100)
    transaction_tax_percent: Decimal = Field(default=Decimal("3.60"), ge=0, le=100)
    hauling_buffer_percent: Decimal = Field(default=Decimal("0.50"), ge=0, le=100)


class RecomputeOpportunitiesRequest(BaseModel):
    snapshot_id: int | None = Field(default=None, ge=1)
    fees: FeeAssumptions = Field(default_factory=FeeAssumptions)
    min_profit_per_unit: Decimal = Field(default=Decimal("0.01"), gt=0)


class RecomputeOpportunitiesResponse(BaseModel):
    snapshot_id: int
    opportunities_created: int
    fees: FeeAssumptions
    computed_at: datetime


class OpportunityRow(BaseModel):
    id: int
    snapshot_id: int
    item_type_id: int
    item_name: str
    source_station_name: str
    source_region_id: int | None = None
    source_region_name: str | None = None
    destination_station_name: str
    destination_region_id: int | None = None
    destination_region_name: str | None = None
    buy_price: Decimal
    sell_price: Decimal
    gross_margin: Decimal
    margin_percent: Decimal
    estimated_profit: Decimal
    available_volume: int
    confidence_score: Decimal | None
    daily_volume_estimate: Decimal | None = None
    trend_percent: Decimal | None = None
    turnover_estimate: Decimal | None = None
    competition_score: Decimal | None = None
    stale_score: Decimal | None = None
    volatility_score: Decimal | None = None
    composite_score: Decimal | None = None
    ranking_explanation: list[str] = Field(default_factory=list)
    recorded_at: datetime


class OpportunityQueryParams(BaseModel):
    snapshot_id: int | None = None
    item_name: str | None = None
    source_station_name: str | None = None
    destination_station_name: str | None = None
    source_region_id: int | None = None
    destination_region_id: int | None = None
    min_estimated_profit: float | None = None
    min_margin_percent: float | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class OpportunityListResponse(BaseModel):
    snapshot_id: int | None
    total: int
    limit: int
    offset: int
    items: list[OpportunityRow]


class OpportunityHistoryRow(BaseModel):
    snapshot_id: int
    estimated_profit: Decimal
    margin_percent: Decimal
    available_volume: int
    confidence_score: Decimal | None
    composite_score: Decimal | None = None
    recorded_at: datetime


class OpportunityHistoryResponse(BaseModel):
    item_type_id: int
    source_region_id: int | None = None
    destination_region_id: int | None = None
    total: int
    items: list[OpportunityHistoryRow]
