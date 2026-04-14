from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.watchlist import DEFAULT_SCOPE_TYPE


class AlertRuleConditions(BaseModel):
    min_estimated_profit: Decimal | None = Field(default=None, ge=0)
    min_margin_percent: Decimal | None = None
    max_capital_required: Decimal | None = Field(default=None, ge=0)
    min_daily_volume: Decimal | None = Field(default=None, ge=0)
    min_profit_per_m3: Decimal | None = Field(default=None, ge=0)
    item_type_ids: list[int] = Field(default_factory=list)
    source_region_id: int | None = Field(default=None, ge=1)
    target_region_id: int | None = Field(default=None, ge=1)


class AlertRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    is_enabled: bool = True
    scope_type: str = Field(default=DEFAULT_SCOPE_TYPE, min_length=1, max_length=50)
    rule_json: AlertRuleConditions


class AlertRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    is_enabled: bool | None = None
    scope_type: str | None = Field(default=None, min_length=1, max_length=50)
    rule_json: AlertRuleConditions | None = None


class AlertRuleResponse(BaseModel):
    id: int
    name: str
    is_enabled: bool
    scope_type: str
    rule_json: AlertRuleConditions
    last_evaluated_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AlertRuleListResponse(BaseModel):
    total: int
    items: list[AlertRuleResponse]


class EvaluateAlertsRequest(BaseModel):
    snapshot_id: int | None = Field(default=None, ge=1)
    scope_type: str = Field(default=DEFAULT_SCOPE_TYPE, min_length=1, max_length=50)


class EvaluateAlertsResponse(BaseModel):
    snapshot_id: int
    evaluated_rules: int
    generated_alerts: int
    deduped_alerts: int
    evaluated_at: datetime


class GeneratedAlertPayload(BaseModel):
    item_name: str
    source_station_name: str
    destination_station_name: str
    source_region_name: str | None
    target_region_name: str | None
    estimated_profit: Decimal
    margin_percent: Decimal
    capital_required: Decimal
    daily_volume_estimate: Decimal | None = None
    profit_per_m3: Decimal | None = None


class GeneratedAlertResponse(BaseModel):
    id: int
    alert_rule_id: int
    alert_rule_name: str
    snapshot_id: int | None
    item_type_id: int
    item_name: str
    source_region_id: int | None
    source_region_name: str | None
    target_region_id: int | None
    target_region_name: str | None
    payload_json: GeneratedAlertPayload
    triggered_at: datetime
    is_read: bool


class GeneratedAlertListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[GeneratedAlertResponse]


class AlertReadUpdate(BaseModel):
    is_read: bool = True


class AlertReadResponse(BaseModel):
    id: int
    is_read: bool


class MarkAllAlertsReadRequest(BaseModel):
    scope_type: str = Field(default=DEFAULT_SCOPE_TYPE, min_length=1, max_length=50)


class MarkAllAlertsReadResponse(BaseModel):
    scope_type: str
    updated: int