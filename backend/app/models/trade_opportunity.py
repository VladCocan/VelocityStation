from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class TradeOpportunity(Base):
    __tablename__ = "trade_opportunities"

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True
    )
    item_type_id: Mapped[int] = mapped_column(
        ForeignKey("item_types.id", ondelete="CASCADE"), index=True
    )
    source_station_id: Mapped[int] = mapped_column(
        ForeignKey("stations_or_hubs.id", ondelete="CASCADE"),
        index=True,
    )
    destination_station_id: Mapped[int] = mapped_column(
        ForeignKey("stations_or_hubs.id", ondelete="CASCADE"),
        index=True,
    )
    buy_price: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    sell_price: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    gross_margin: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    margin_percent: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    estimated_profit: Mapped[Decimal] = mapped_column(Numeric(20, 2), index=True)
    available_volume: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    snapshot = relationship("MarketSnapshot", back_populates="trade_opportunities")
    analytics = relationship(
        "OpportunityAnalytics",
        back_populates="trade_opportunity",
        cascade="all, delete-orphan",
        uselist=False,
    )
    item_type = relationship("ItemType", back_populates="trade_opportunities")
    source_station = relationship(
        "StationOrHub",
        back_populates="source_trade_opportunities",
        foreign_keys=[source_station_id],
    )
    destination_station = relationship(
        "StationOrHub",
        back_populates="destination_trade_opportunities",
        foreign_keys=[destination_station_id],
    )
