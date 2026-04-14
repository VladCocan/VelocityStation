from __future__ import annotations

from decimal import Decimal

from sqlalchemy import Select, delete, desc, func, select
from sqlalchemy.orm import Session, aliased, joinedload

from app.models.item_type import ItemType
from app.models.market_orders_summary import MarketOrdersSummary
from app.models.market_snapshot import MarketSnapshot
from app.models.opportunity_analytics import OpportunityAnalytics
from app.models.station_or_hub import StationOrHub
from app.models.trade_opportunity import TradeOpportunity
from app.schemas.opportunity import OpportunityQueryParams


class OpportunityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_snapshot_summaries(self, snapshot_id: int) -> list[MarketOrdersSummary]:
        query = (
            select(MarketOrdersSummary)
            .where(MarketOrdersSummary.snapshot_id == snapshot_id)
            .options(
                joinedload(MarketOrdersSummary.item_type),
                joinedload(MarketOrdersSummary.station_or_hub),
            )
        )
        return list(self.session.scalars(query).unique().all())

    def replace_snapshot_opportunities(
        self,
        snapshot_id: int,
        opportunities: list[TradeOpportunity],
    ) -> int:
        try:
            self.session.execute(
                delete(TradeOpportunity).where(TradeOpportunity.snapshot_id == snapshot_id)
            )
            if opportunities:
                self.session.add_all(opportunities)
            self.session.commit()
            return len(opportunities)
        except Exception:
            self.session.rollback()
            raise

    def replace_snapshot_analytics(
        self,
        snapshot_id: int,
        analytics_rows: list[OpportunityAnalytics],
    ) -> int:
        try:
            self.session.execute(
                delete(OpportunityAnalytics).where(OpportunityAnalytics.snapshot_id == snapshot_id)
            )
            if analytics_rows:
                self.session.add_all(analytics_rows)
            self.session.commit()
            return len(analytics_rows)
        except Exception:
            self.session.rollback()
            raise

    def snapshot_exists(self, snapshot_id: int) -> bool:
        return (
            self.session.scalar(
                select(func.count())
                .select_from(MarketSnapshot)
                .where(MarketSnapshot.id == snapshot_id)
            )
            > 0
        )

    def get_opportunities(
        self, params: OpportunityQueryParams
    ) -> tuple[int, list[TradeOpportunity], int | None]:
        source_station = aliased(StationOrHub)
        destination_station = aliased(StationOrHub)

        query: Select[tuple[TradeOpportunity]] = (
            select(TradeOpportunity)
            .join(ItemType, TradeOpportunity.item_type_id == ItemType.id)
            .join(source_station, TradeOpportunity.source_station_id == source_station.id)
            .join(
                destination_station,
                TradeOpportunity.destination_station_id == destination_station.id,
            )
            .options(
                joinedload(TradeOpportunity.item_type),
                joinedload(TradeOpportunity.source_station),
                joinedload(TradeOpportunity.destination_station),
                joinedload(TradeOpportunity.analytics),
            )
            .order_by(
                desc(TradeOpportunity.estimated_profit), desc(TradeOpportunity.margin_percent)
            )
        )

        selected_snapshot_id = params.snapshot_id
        if selected_snapshot_id is None:
            selected_snapshot_id = self.session.scalar(
                select(func.max(TradeOpportunity.snapshot_id))
            )

        if selected_snapshot_id is None:
            return 0, [], None

        query = query.where(TradeOpportunity.snapshot_id == selected_snapshot_id)

        if params.item_name:
            query = query.where(ItemType.name.ilike(f"%{params.item_name}%"))
        if params.source_station_name:
            query = query.where(source_station.name.ilike(f"%{params.source_station_name}%"))
        if params.destination_station_name:
            query = query.where(
                destination_station.name.ilike(f"%{params.destination_station_name}%")
            )
        if params.source_region_id is not None:
            query = query.where(source_station.region_id == params.source_region_id)
        if params.destination_region_id is not None:
            query = query.where(destination_station.region_id == params.destination_region_id)
        if params.min_estimated_profit is not None:
            query = query.where(
                TradeOpportunity.estimated_profit >= Decimal(str(params.min_estimated_profit))
            )
        if params.min_margin_percent is not None:
            query = query.where(
                TradeOpportunity.margin_percent >= Decimal(str(params.min_margin_percent))
            )

        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.session.scalars(query.offset(params.offset).limit(params.limit)).unique().all()
        )
        return total, rows, selected_snapshot_id

    def get_latest_opportunity_snapshot_id(self) -> int | None:
        return self.session.scalar(select(func.max(TradeOpportunity.snapshot_id)))

    def get_snapshot_opportunities_for_evaluation(self, snapshot_id: int) -> list[TradeOpportunity]:
        query = (
            select(TradeOpportunity)
            .options(
                joinedload(TradeOpportunity.item_type),
                joinedload(TradeOpportunity.source_station).joinedload(StationOrHub.region),
                joinedload(TradeOpportunity.destination_station).joinedload(StationOrHub.region),
                joinedload(TradeOpportunity.analytics),
            )
            .where(TradeOpportunity.snapshot_id == snapshot_id)
            .order_by(
                desc(TradeOpportunity.estimated_profit),
                desc(TradeOpportunity.margin_percent),
            )
        )
        return list(self.session.scalars(query).unique().all())

    def get_recent_route_history(
        self,
        item_type_id: int,
        source_station_id: int,
        destination_station_id: int,
        limit: int,
        exclude_snapshot_id: int | None = None,
    ) -> list[TradeOpportunity]:
        query = (
            select(TradeOpportunity)
            .options(joinedload(TradeOpportunity.analytics))
            .where(
                TradeOpportunity.item_type_id == item_type_id,
                TradeOpportunity.source_station_id == source_station_id,
                TradeOpportunity.destination_station_id == destination_station_id,
            )
            .order_by(desc(TradeOpportunity.snapshot_id), desc(TradeOpportunity.id))
        )
        if exclude_snapshot_id is not None:
            query = query.where(TradeOpportunity.snapshot_id != exclude_snapshot_id)
        return list(self.session.scalars(query.limit(limit)).unique().all())

    def get_opportunity_history(
        self,
        item_type_id: int,
        source_region_id: int | None,
        destination_region_id: int | None,
        limit: int,
    ) -> list[TradeOpportunity]:
        source_station = aliased(StationOrHub)
        destination_station = aliased(StationOrHub)
        query = (
            select(TradeOpportunity)
            .join(source_station, TradeOpportunity.source_station_id == source_station.id)
            .join(destination_station, TradeOpportunity.destination_station_id == destination_station.id)
            .options(
                joinedload(TradeOpportunity.item_type),
                joinedload(TradeOpportunity.source_station).joinedload(StationOrHub.region),
                joinedload(TradeOpportunity.destination_station).joinedload(StationOrHub.region),
                joinedload(TradeOpportunity.analytics),
            )
            .where(TradeOpportunity.item_type_id == item_type_id)
            .order_by(desc(TradeOpportunity.snapshot_id), desc(TradeOpportunity.id))
        )
        if source_region_id is not None:
            query = query.where(source_station.region_id == source_region_id)
        if destination_region_id is not None:
            query = query.where(destination_station.region_id == destination_region_id)
        return list(self.session.scalars(query.limit(limit)).unique().all())
