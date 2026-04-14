from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class StationOrHub(Base):
    __tablename__ = "stations_or_hubs"

    id: Mapped[int] = mapped_column(primary_key=True)
    eve_location_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    region_id: Mapped[int] = mapped_column(
        ForeignKey("regions.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    system_name: Mapped[str] = mapped_column(String(255))
    station_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_trade_hub: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    region = relationship("Region", back_populates="stations_or_hubs")
    market_order_summaries = relationship("MarketOrdersSummary", back_populates="station_or_hub")
    source_trade_opportunities = relationship(
        "TradeOpportunity",
        back_populates="source_station",
        foreign_keys="TradeOpportunity.source_station_id",
    )
    destination_trade_opportunities = relationship(
        "TradeOpportunity",
        back_populates="destination_station",
        foreign_keys="TradeOpportunity.destination_station_id",
    )
