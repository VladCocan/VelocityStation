from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PlanFeature(BaseModel):
    feature_code: str
    is_enabled: bool
    limit_value: int | None


class PlanDefinition(BaseModel):
    code: str
    label: str
    price_label: str
    features: list[PlanFeature]


class BillingOverviewResponse(BaseModel):
    current_plan_code: str
    current_plan_label: str
    subscription_status: str
    current_period_end: datetime | None
    plans: list[PlanDefinition]
    entitlements: list[PlanFeature]


class CheckoutSessionRequest(BaseModel):
    plan_code: str = Field(min_length=1, max_length=64)


class CheckoutSessionResponse(BaseModel):
    provider: str
    checkout_url: str
    plan_code: str


class BillingWebhookRequest(BaseModel):
    event_type: str = Field(min_length=1, max_length=128)
    provider_event_id: str = Field(min_length=1, max_length=255)
    user_email: str | None = None
    plan_code: str | None = None
    status: str | None = None


class BillingWebhookResponse(BaseModel):
    provider_event_id: str
    handled: bool


class EntitlementStatusResponse(BaseModel):
    feature_code: str
    is_enabled: bool
    limit_value: int | None