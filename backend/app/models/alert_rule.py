from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    scope_type: Mapped[str] = mapped_column(String(50), default="default", server_default="default")
    rule_json: Mapped[dict[str, object]] = mapped_column(JSON)
    last_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    generated_alerts = relationship(
        "GeneratedAlert",
        back_populates="alert_rule",
        cascade="all, delete-orphan",
        order_by="GeneratedAlert.triggered_at.desc()",
    )
    owner_user = relationship("User", back_populates="alert_rules")