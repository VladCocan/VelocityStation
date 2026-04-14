from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class MarketOrdersSummary(Base):
    __tablename__ = "market_orders_summary"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "item_type_id",
            "station_or_hub_id",
            name="uq_market_orders_summary_snapshot_item_station",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True
    )
    item_type_id: Mapped[int] = mapped_column(
        ForeignKey("item_types.id", ondelete="CASCADE"), index=True
    )
    station_or_hub_id: Mapped[int] = mapped_column(
        ForeignKey("stations_or_hubs.id", ondelete="CASCADE"),
        index=True,
    )
    buy_price_max: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    sell_price_min: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    buy_volume: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    sell_volume: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    daily_volume_estimate: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    spread_absolute: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    spread_percent: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    snapshot = relationship("MarketSnapshot", back_populates="market_order_summaries")
    item_type = relationship("ItemType", back_populates="market_order_summaries")
    station_or_hub = relationship("StationOrHub", back_populates="market_order_summaries")
