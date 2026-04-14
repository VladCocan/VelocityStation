from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class CharacterSyncRequest(BaseModel):
    linked_character_id: int | None = Field(default=None, ge=1)


class CharacterSyncResponse(BaseModel):
    linked_character_id: int
    records_synced: int
    synced_at: datetime


class CharacterTradingContextSummary(BaseModel):
    linked_characters: int
    total_wallet_balance: Decimal
    active_order_count: int
    trade_relevant_asset_count: int
    synced_character_names: list[str]
    last_wallet_sync_at: datetime | None
    last_orders_sync_at: datetime | None
    last_assets_sync_at: datetime | None