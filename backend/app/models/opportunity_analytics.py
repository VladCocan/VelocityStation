from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, JSON, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class OpportunityAnalytics(Base):
    __tablename__ = "opportunity_analytics"

    id: Mapped[int] = mapped_column(primary_key=True)
    trade_opportunity_id: Mapped[int] = mapped_column(
        ForeignKey("trade_opportunities.id", ondelete="CASCADE"), unique=True, index=True
    )
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True)
    trend_percent: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    turnover_estimate: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    competition_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    stale_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    volatility_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    composite_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    ranking_explanation: Mapped[list[str]] = mapped_column(JSON, default=list)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    trade_opportunity = relationship("TradeOpportunity", back_populates="analytics")