from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.market import IngestMarketResponse, ProviderName
from app.schemas.opportunity import FeeAssumptions


class EsiConfigCheckResponse(BaseModel):
    selected_provider: ProviderName
    live_ready: bool
    issues: list[str]
    configured_region_ids: list[int]
    configured_region_names: list[str]
    configured_item_type_ids: list[int]
    fallback_item_type_count: int
    item_source: str
    ingestion_mode: str
    max_pages: int
    batch_size: int


class EsiStatusResponse(BaseModel):
    selected_provider: ProviderName
    base_url: str
    user_agent: str
    timeout_seconds: float
    connectivity_ok: bool
    status_code: int | None = None
    status_message: str


class LiveIngestRequest(BaseModel):
    item_type_ids: list[int] | None = None
    recompute: bool = True
    fees: FeeAssumptions = Field(default_factory=FeeAssumptions)
    min_profit_per_unit: Decimal = Field(default=Decimal("0.01"), gt=0)


class LiveIngestResponse(BaseModel):
    provider: ProviderName
    ingested_at: datetime
    ingest: IngestMarketResponse
    opportunities_created: int | None = None


class AdminRecentUserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    groups: list[str]
    is_active: bool
    created_at: datetime


class AdminDashboardOverviewResponse(BaseModel):
    total_users: int
    active_users: int
    admin_users: int
    active_sessions: int
    linked_characters: int
    active_subscriptions: int
    pending_notifications: int
    recent_users: list[AdminRecentUserResponse]