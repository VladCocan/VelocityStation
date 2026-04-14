from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.linked_eve_character import LinkedEveCharacter
from app.models.notification_delivery import NotificationDelivery
from app.models.subscription import Subscription
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.admin import AdminDashboardOverviewResponse, AdminRecentUserResponse


class AdminService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_overview(self) -> AdminDashboardOverviewResponse:
        users = list(
            self.session.scalars(select(User).order_by(User.created_at.desc(), User.id.desc())).all()
        )
        recent_users = [
            AdminRecentUserResponse(
                id=user.id,
                email=user.email,
                display_name=user.display_name,
                groups=user.parsed_groups(),
                is_active=user.is_active,
                created_at=user.created_at,
            )
            for user in users[:8]
        ]

        active_sessions = self.session.scalar(
            select(func.count())
            .select_from(UserSession)
            .where(UserSession.expires_at > datetime.now(UTC))
        ) or 0
        linked_characters = self.session.scalar(
            select(func.count()).select_from(LinkedEveCharacter)
        ) or 0
        active_subscriptions = self.session.scalar(
            select(func.count())
            .select_from(Subscription)
            .where(Subscription.status == "active")
        ) or 0
        pending_notifications = self.session.scalar(
            select(func.count())
            .select_from(NotificationDelivery)
            .where(NotificationDelivery.status == "pending")
        ) or 0

        return AdminDashboardOverviewResponse(
            total_users=len(users),
            active_users=sum(1 for user in users if user.is_active),
            admin_users=sum(1 for user in users if user.is_in_group("admins")),
            active_sessions=active_sessions,
            linked_characters=linked_characters,
            active_subscriptions=active_subscriptions,
            pending_notifications=pending_notifications,
            recent_users=recent_users,
        )