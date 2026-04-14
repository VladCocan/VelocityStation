from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class GeneratedAlert(Base):
    __tablename__ = "generated_alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    alert_rule_id: Mapped[int] = mapped_column(
        ForeignKey("alert_rules.id", ondelete="CASCADE"),
        index=True,
    )
    snapshot_id: Mapped[int | None] = mapped_column(
        ForeignKey("market_snapshots.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    item_type_id: Mapped[int] = mapped_column(
        ForeignKey("item_types.id", ondelete="CASCADE"),
        index=True,
    )
    source_region_id: Mapped[int | None] = mapped_column(
        ForeignKey("regions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    target_region_id: Mapped[int | None] = mapped_column(
        ForeignKey("regions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    scope_type: Mapped[str] = mapped_column(String(50), default="default", server_default="default")
    payload_json: Mapped[dict[str, object]] = mapped_column(JSON)
    dedupe_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    alert_rule = relationship("AlertRule", back_populates="generated_alerts")
    item_type = relationship("ItemType")
    source_region = relationship("Region", foreign_keys=[source_region_id])
    target_region = relationship("Region", foreign_keys=[target_region_id])
    owner_user = relationship("User", back_populates="generated_alerts")