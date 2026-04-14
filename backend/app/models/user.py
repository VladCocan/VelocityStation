from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    display_name: Mapped[str] = mapped_column(String(255))
    group_names: Mapped[str] = mapped_column(Text, default="", server_default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    onboarding_completed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    watchlists = relationship("Watchlist", back_populates="owner_user")
    saved_filters = relationship("SavedFilter", back_populates="owner_user")
    alert_rules = relationship("AlertRule", back_populates="owner_user")
    generated_alerts = relationship("GeneratedAlert", back_populates="owner_user")
    linked_eve_characters = relationship(
        "LinkedEveCharacter", back_populates="user", cascade="all, delete-orphan"
    )
    notification_channels = relationship(
        "NotificationChannel", back_populates="user", cascade="all, delete-orphan"
    )
    notification_preference = relationship(
        "NotificationPreference",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    billing_customer = relationship(
        "BillingCustomer",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    billing_entitlements = relationship(
        "BillingEntitlement", back_populates="user", cascade="all, delete-orphan"
    )

    def parsed_groups(self) -> list[str]:
        return [group.strip() for group in self.group_names.split(",") if group.strip()]

    def is_in_group(self, group_name: str) -> bool:
        return group_name in self.parsed_groups()