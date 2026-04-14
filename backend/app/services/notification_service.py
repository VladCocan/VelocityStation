from __future__ import annotations

from datetime import UTC, datetime, timedelta
import smtplib
from email.message import EmailMessage

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.models.generated_alert import GeneratedAlert
from app.models.notification_channel import NotificationChannel
from app.models.notification_delivery import NotificationDelivery
from app.models.notification_preference import NotificationPreference
from app.models.user import User
from app.schemas.notification import (
    NotificationChannelCreate,
    NotificationChannelListResponse,
    NotificationChannelResponse,
    NotificationChannelUpdate,
    NotificationDeliveryListResponse,
    NotificationDeliveryResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationProcessResponse,
)
from app.services.billing_service import BillingService


class NotificationService:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self.billing = BillingService(session, self.settings)

    def get_preferences(self, user: User) -> NotificationPreferenceResponse:
        preference = self._ensure_preference(user.id)
        return NotificationPreferenceResponse(
            in_app_enabled=preference.in_app_enabled,
            email_enabled=preference.email_enabled,
            webhook_enabled=preference.webhook_enabled,
            updated_at=preference.updated_at,
        )

    def update_preferences(
        self,
        user: User,
        payload: NotificationPreferenceUpdate,
    ) -> NotificationPreferenceResponse:
        preference = self._ensure_preference(user.id)
        if payload.in_app_enabled is not None:
            preference.in_app_enabled = payload.in_app_enabled
        if payload.email_enabled is not None:
            preference.email_enabled = payload.email_enabled
        if payload.webhook_enabled is not None:
            preference.webhook_enabled = payload.webhook_enabled
        self.session.commit()
        return self.get_preferences(user)

    def list_channels(self, user: User) -> NotificationChannelListResponse:
        channels = list(
            self.session.scalars(
                select(NotificationChannel)
                .where(NotificationChannel.user_id == user.id)
                .order_by(NotificationChannel.created_at.desc())
            ).all()
        )
        return NotificationChannelListResponse(
            total=len(channels),
            items=[self._to_channel_response(channel) for channel in channels],
        )

    def create_channel(self, user: User, payload: NotificationChannelCreate) -> NotificationChannelResponse:
        current_count = self.session.scalar(
            select(func.count())
            .select_from(NotificationChannel)
            .where(NotificationChannel.user_id == user.id)
        ) or 0
        self.billing.enforce_feature_limit(user, "notification_channels", current_count)
        channel = NotificationChannel(
            user_id=user.id,
            channel_type=payload.channel_type,
            destination=payload.destination,
            config_json={},
            is_enabled=True,
        )
        self.session.add(channel)
        self.session.commit()
        return self._to_channel_response(channel)

    def update_channel(
        self,
        user: User,
        channel_id: int,
        payload: NotificationChannelUpdate,
    ) -> NotificationChannelResponse:
        channel = self._get_channel(user.id, channel_id)
        if channel is None:
            raise ValueError("Notification channel not found")
        if payload.destination is not None:
            channel.destination = payload.destination
        if payload.is_enabled is not None:
            channel.is_enabled = payload.is_enabled
        self.session.commit()
        return self._to_channel_response(channel)

    def delete_channel(self, user: User, channel_id: int) -> None:
        channel = self._get_channel(user.id, channel_id)
        if channel is None:
            raise ValueError("Notification channel not found")
        self.session.delete(channel)
        self.session.commit()

    def list_deliveries(self, user: User) -> NotificationDeliveryListResponse:
        deliveries = list(
            self.session.scalars(
                select(NotificationDelivery)
                .where(NotificationDelivery.user_id == user.id)
                .order_by(NotificationDelivery.created_at.desc())
                .limit(100)
            ).all()
        )
        return NotificationDeliveryListResponse(
            total=len(deliveries),
            items=[self._to_delivery_response(delivery) for delivery in deliveries],
        )

    def queue_alert_notifications_for_user(self, user: User) -> int:
        preference = self._ensure_preference(user.id)
        alerts = list(
            self.session.scalars(
                select(GeneratedAlert)
                .where(GeneratedAlert.owner_user_id == user.id)
                .order_by(GeneratedAlert.triggered_at.desc())
            ).all()
        )
        channels = list(
            self.session.scalars(
                select(NotificationChannel).where(
                    NotificationChannel.user_id == user.id,
                    NotificationChannel.is_enabled.is_(True),
                )
            ).all()
        )

        queued = 0
        for alert in alerts:
            if preference.in_app_enabled:
                queued += self._ensure_delivery(user.id, alert, None, "in_app")
            for channel in channels:
                if channel.channel_type == "email" and preference.email_enabled:
                    queued += self._ensure_delivery(user.id, alert, channel, "email")
                if channel.channel_type == "webhook" and preference.webhook_enabled:
                    queued += self._ensure_delivery(user.id, alert, channel, "webhook")
        self.session.commit()
        return queued

    def process_pending_deliveries(self, user: User | None = None) -> NotificationProcessResponse:
        query = select(NotificationDelivery).where(
            NotificationDelivery.status == "pending",
            (NotificationDelivery.next_attempt_at.is_(None))
            | (NotificationDelivery.next_attempt_at <= datetime.now(UTC)),
        )
        if user is not None:
            query = query.where(NotificationDelivery.user_id == user.id)
        deliveries = list(self.session.scalars(query.order_by(NotificationDelivery.created_at.asc())).all())
        delivered = 0
        failed = 0
        for delivery in deliveries:
            try:
                if delivery.channel_type == "in_app":
                    delivery.status = "delivered"
                    delivery.delivered_at = datetime.now(UTC)
                elif delivery.channel_type == "email":
                    self._deliver_email(delivery)
                    delivery.status = "delivered"
                    delivery.delivered_at = datetime.now(UTC)
                elif delivery.channel_type == "webhook":
                    self._deliver_webhook(delivery)
                    delivery.status = "delivered"
                    delivery.delivered_at = datetime.now(UTC)
                delivered += 1
                delivery.attempt_count += 1
            except Exception as exc:
                delivery.attempt_count += 1
                delivery.last_error = str(exc)
                if delivery.attempt_count >= self.settings.notification_retry_limit:
                    delivery.status = "failed"
                else:
                    delivery.next_attempt_at = datetime.now(UTC) + timedelta(
                        seconds=self.settings.notification_retry_backoff_seconds * delivery.attempt_count
                    )
                failed += 1
        self.session.commit()
        return NotificationProcessResponse(queued=len(deliveries), delivered=delivered, failed=failed)

    def _ensure_preference(self, user_id: int) -> NotificationPreference:
        preference = self.session.scalar(
            select(NotificationPreference).where(NotificationPreference.user_id == user_id)
        )
        if preference is None:
            preference = NotificationPreference(user_id=user_id)
            self.session.add(preference)
            self.session.commit()
            self.session.refresh(preference)
        return preference

    def _get_channel(self, user_id: int, channel_id: int) -> NotificationChannel | None:
        return self.session.scalar(
            select(NotificationChannel).where(
                NotificationChannel.id == channel_id,
                NotificationChannel.user_id == user_id,
            )
        )

    def _ensure_delivery(
        self,
        user_id: int,
        alert: GeneratedAlert,
        channel: NotificationChannel | None,
        channel_type: str,
    ) -> int:
        existing = self.session.scalar(
            select(NotificationDelivery).where(
                NotificationDelivery.user_id == user_id,
                NotificationDelivery.generated_alert_id == alert.id,
                NotificationDelivery.channel_type == channel_type,
            )
        )
        if existing is not None:
            return 0
        self.session.add(
            NotificationDelivery(
                user_id=user_id,
                generated_alert_id=alert.id,
                channel_id=channel.id if channel is not None else None,
                channel_type=channel_type,
                status="pending",
                payload_json=alert.payload_json,
            )
        )
        return 1

    def _deliver_email(self, delivery: NotificationDelivery) -> None:
        if not self.settings.notification_smtp_host:
            raise ValueError("SMTP host is not configured")
        message = EmailMessage()
        message["Subject"] = "VelocityStation alert"
        message["From"] = self.settings.notification_email_from
        destination = delivery.channel.destination if delivery.channel is not None else ""
        message["To"] = destination
        message.set_content(str(delivery.payload_json))

        with smtplib.SMTP(self.settings.notification_smtp_host, self.settings.notification_smtp_port) as smtp:
            if self.settings.notification_smtp_use_tls:
                smtp.starttls()
            if self.settings.notification_smtp_username:
                smtp.login(
                    self.settings.notification_smtp_username,
                    self.settings.notification_smtp_password,
                )
            smtp.send_message(message)

    def _deliver_webhook(self, delivery: NotificationDelivery) -> None:
        destination = delivery.channel.destination if delivery.channel is not None else None
        if not destination:
            raise ValueError("Webhook destination is missing")
        response = httpx.post(
            destination,
            json=delivery.payload_json,
            timeout=self.settings.notification_webhook_timeout_seconds,
            headers={"User-Agent": self.settings.esi_user_agent},
        )
        response.raise_for_status()

    def _to_channel_response(self, channel: NotificationChannel) -> NotificationChannelResponse:
        return NotificationChannelResponse(
            id=channel.id,
            channel_type=channel.channel_type,
            destination=channel.destination,
            is_enabled=channel.is_enabled,
            created_at=channel.created_at,
            updated_at=channel.updated_at,
        )

    def _to_delivery_response(self, delivery: NotificationDelivery) -> NotificationDeliveryResponse:
        return NotificationDeliveryResponse(
            id=delivery.id,
            channel_type=delivery.channel_type,
            status=delivery.status,
            attempt_count=delivery.attempt_count,
            delivered_at=delivery.delivered_at,
            last_error=delivery.last_error,
            created_at=delivery.created_at,
        )