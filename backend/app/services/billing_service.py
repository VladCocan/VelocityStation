from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.models.billing_customer import BillingCustomer
from app.models.billing_entitlement import BillingEntitlement
from app.models.billing_event import BillingEvent
from app.models.subscription import Subscription
from app.models.user import User
from app.schemas.billing import (
    BillingOverviewResponse,
    BillingWebhookRequest,
    BillingWebhookResponse,
    CheckoutSessionResponse,
    PlanDefinition,
    PlanFeature,
)


PLAN_DEFINITIONS: dict[str, dict[str, object]] = {
    "free": {
        "label": "Free",
        "price_label": "$0",
        "features": {
            "watchlists": 2,
            "saved_filters": 3,
            "alert_rules": 3,
            "linked_characters": 1,
            "notification_channels": 2,
        },
    },
    "pro": {
        "label": "Pro",
        "price_label": "$12 / month",
        "features": {
            "watchlists": 25,
            "saved_filters": 50,
            "alert_rules": 50,
            "linked_characters": 5,
            "notification_channels": 10,
        },
    },
}


class BillingService:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()

    def bootstrap_user(self, user: User) -> None:
        if self.session.scalar(select(BillingCustomer).where(BillingCustomer.user_id == user.id)) is None:
            self.session.add(
                BillingCustomer(
                    user_id=user.id,
                    provider=self.settings.billing_provider,
                    provider_customer_id=f"cust_{user.id}",
                )
            )

        if self._get_current_subscription(user.id) is None:
            self.session.add(
                Subscription(
                    user_id=user.id,
                    provider=self.settings.billing_provider,
                    provider_subscription_id=f"sub_free_{user.id}",
                    plan_code=self.settings.billing_free_plan_code,
                    status="active",
                    current_period_end=datetime.now(UTC) + timedelta(days=3650),
                )
            )

        self._sync_entitlements(user.id, self.settings.billing_free_plan_code)

    def get_overview(self, user: User) -> BillingOverviewResponse:
        subscription = self._get_current_subscription(user.id)
        plan_code = subscription.plan_code if subscription is not None else self.settings.billing_free_plan_code
        entitlements = self._get_entitlements(user.id)
        return BillingOverviewResponse(
            current_plan_code=plan_code,
            current_plan_label=self._plan_definition(plan_code)["label"],
            subscription_status=subscription.status if subscription is not None else "active",
            current_period_end=subscription.current_period_end if subscription is not None else None,
            plans=self.list_plan_definitions(),
            entitlements=[
                PlanFeature(
                    feature_code=entitlement.feature_code,
                    is_enabled=entitlement.is_enabled,
                    limit_value=entitlement.limit_value,
                )
                for entitlement in entitlements
            ],
        )

    def list_plan_definitions(self) -> list[PlanDefinition]:
        plans: list[PlanDefinition] = []
        for plan_code, definition in PLAN_DEFINITIONS.items():
            plans.append(
                PlanDefinition(
                    code=plan_code,
                    label=definition["label"],
                    price_label=definition["price_label"],
                    features=[
                        PlanFeature(
                            feature_code=feature_code,
                            is_enabled=True,
                            limit_value=limit_value,
                        )
                        for feature_code, limit_value in definition["features"].items()
                    ],
                )
            )
        return plans

    def create_checkout_session(self, user: User, plan_code: str) -> CheckoutSessionResponse:
        if plan_code not in PLAN_DEFINITIONS:
            raise ValueError("Unknown plan code")
        return CheckoutSessionResponse(
            provider=self.settings.billing_provider,
            checkout_url=f"{self.settings.billing_mock_checkout_base_url}?plan={plan_code}&email={user.email}",
            plan_code=plan_code,
        )

    def handle_webhook(self, payload: BillingWebhookRequest) -> BillingWebhookResponse:
        existing_event = self.session.scalar(
            select(BillingEvent).where(BillingEvent.provider_event_id == payload.provider_event_id)
        )
        if existing_event is not None:
            return BillingWebhookResponse(provider_event_id=payload.provider_event_id, handled=True)

        event = BillingEvent(
            provider=self.settings.billing_provider,
            event_type=payload.event_type,
            provider_event_id=payload.provider_event_id,
            payload_json=payload.model_dump(mode="json", exclude_none=True),
        )
        self.session.add(event)

        if payload.user_email:
            user = self.session.scalar(select(User).where(User.email == payload.user_email.lower()))
            if user is not None and payload.plan_code:
                self._upsert_subscription(user.id, payload.plan_code, payload.status or "active")
                self._sync_entitlements(user.id, payload.plan_code)

        self.session.commit()
        return BillingWebhookResponse(provider_event_id=payload.provider_event_id, handled=True)

    def enforce_feature_limit(self, user: User, feature_code: str, current_count: int) -> None:
        entitlement = self.session.scalar(
            select(BillingEntitlement).where(
                BillingEntitlement.user_id == user.id,
                BillingEntitlement.feature_code == feature_code,
            )
        )
        if entitlement is None:
            return
        if not entitlement.is_enabled:
            raise ValueError(f"Feature {feature_code} is disabled for the current plan")
        if entitlement.limit_value is not None and current_count >= entitlement.limit_value:
            raise ValueError(f"Current plan limit reached for {feature_code}")

    def _get_current_subscription(self, user_id: int) -> Subscription | None:
        return self.session.scalar(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .order_by(Subscription.updated_at.desc(), Subscription.id.desc())
        )

    def _get_entitlements(self, user_id: int) -> list[BillingEntitlement]:
        return list(
            self.session.scalars(
                select(BillingEntitlement)
                .where(BillingEntitlement.user_id == user_id)
                .order_by(BillingEntitlement.feature_code.asc())
            ).all()
        )

    def _sync_entitlements(self, user_id: int, plan_code: str) -> None:
        definition = self._plan_definition(plan_code)
        self.session.execute(delete(BillingEntitlement).where(BillingEntitlement.user_id == user_id))
        for feature_code, limit_value in definition["features"].items():
            self.session.add(
                BillingEntitlement(
                    user_id=user_id,
                    feature_code=feature_code,
                    is_enabled=True,
                    limit_value=limit_value,
                    source="plan",
                )
            )

    def _upsert_subscription(self, user_id: int, plan_code: str, status: str) -> Subscription:
        subscription = self._get_current_subscription(user_id)
        if subscription is None:
            subscription = Subscription(
                user_id=user_id,
                provider=self.settings.billing_provider,
                provider_subscription_id=f"sub_{plan_code}_{user_id}",
                plan_code=plan_code,
                status=status,
                current_period_end=datetime.now(UTC) + timedelta(days=30),
            )
            self.session.add(subscription)
        else:
            subscription.plan_code = plan_code
            subscription.status = status
            subscription.current_period_end = datetime.now(UTC) + timedelta(days=30)
        return subscription

    def _plan_definition(self, plan_code: str) -> dict[str, object]:
        if plan_code not in PLAN_DEFINITIONS:
            raise ValueError("Unknown plan code")
        return PLAN_DEFINITIONS[plan_code]