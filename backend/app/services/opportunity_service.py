from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models.item_type import ItemType
from app.repositories.market_repository import MarketRepository
from app.repositories.opportunity_repository import OpportunityRepository
from app.schemas.opportunity import (
    FeeAssumptions,
    OpportunityHistoryResponse,
    OpportunityHistoryRow,
    OpportunityListResponse,
    OpportunityQueryParams,
    OpportunityRow,
    RecomputeOpportunitiesRequest,
    RecomputeOpportunitiesResponse,
)
from app.models.market_orders_summary import MarketOrdersSummary
from app.models.trade_opportunity import TradeOpportunity
from app.services.cache_service import CacheService


class OpportunityService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.settings = get_settings()
        self.market_repository = MarketRepository(session)
        self.opportunity_repository = OpportunityRepository(session)
        self.cache = CacheService(self.settings)

    def recompute_opportunities(
        self,
        request: RecomputeOpportunitiesRequest,
    ) -> RecomputeOpportunitiesResponse:
        snapshot = (
            self.market_repository.get_snapshot_by_id(request.snapshot_id)
            if request.snapshot_id is not None
            else self.market_repository.get_latest_snapshot()
        )
        if snapshot is None:
            raise ValueError("No market snapshot available for recomputation")

        summaries = self.opportunity_repository.get_snapshot_summaries(snapshot.id)
        grouped: dict[int, list[MarketOrdersSummary]] = defaultdict(list)
        for summary in summaries:
            grouped[summary.item_type_id].append(summary)

        opportunities: list[TradeOpportunity] = []
        for item_summaries in grouped.values():
            computed = self._compute_item_opportunity(
                item_summaries, snapshot.id, request.fees, request.min_profit_per_unit
            )
            if computed is not None:
                opportunities.append(computed)

        created = self.opportunity_repository.replace_snapshot_opportunities(
            snapshot.id, opportunities
        )
        self.cache.invalidate_registered("vs:registry:opportunities")
        return RecomputeOpportunitiesResponse(
            snapshot_id=snapshot.id,
            opportunities_created=created,
            fees=request.fees,
            computed_at=datetime.now(UTC),
        )

    def list_opportunities(self, params: OpportunityQueryParams) -> OpportunityListResponse:
        cache_key = self.cache.build_key(
            "opportunities",
            {
                "snapshot_id": params.snapshot_id,
                "item_name": params.item_name or "",
                "source_station_name": params.source_station_name or "",
                "destination_station_name": params.destination_station_name or "",
                "min_estimated_profit": params.min_estimated_profit,
                "min_margin_percent": params.min_margin_percent,
                "limit": params.limit,
                "offset": params.offset,
            },
        )
        cached_payload = self.cache.get_json(cache_key)
        if cached_payload is not None:
            return OpportunityListResponse.model_validate(cached_payload)

        total, rows, snapshot_id = self.opportunity_repository.get_opportunities(params)
        response = OpportunityListResponse(
            snapshot_id=snapshot_id,
            total=total,
            limit=params.limit,
            offset=params.offset,
            items=[
                OpportunityRow(
                    id=row.id,
                    snapshot_id=row.snapshot_id,
                    item_type_id=row.item_type_id,
                    item_name=row.item_type.name,
                    source_station_name=row.source_station.name,
                    source_region_id=row.source_station.region_id,
                    source_region_name=row.source_station.region.name if row.source_station.region else None,
                    destination_station_name=row.destination_station.name,
                    destination_region_id=row.destination_station.region_id,
                    destination_region_name=row.destination_station.region.name
                    if row.destination_station.region
                    else None,
                    buy_price=row.buy_price,
                    sell_price=row.sell_price,
                    gross_margin=row.gross_margin,
                    margin_percent=row.margin_percent,
                    estimated_profit=row.estimated_profit,
                    available_volume=row.available_volume,
                    confidence_score=row.confidence_score,
                    daily_volume_estimate=self._daily_volume_estimate(row),
                    trend_percent=row.analytics.trend_percent if row.analytics else None,
                    turnover_estimate=row.analytics.turnover_estimate if row.analytics else None,
                    competition_score=row.analytics.competition_score if row.analytics else None,
                    stale_score=row.analytics.stale_score if row.analytics else None,
                    volatility_score=row.analytics.volatility_score if row.analytics else None,
                    composite_score=row.analytics.composite_score if row.analytics else None,
                    ranking_explanation=row.analytics.ranking_explanation if row.analytics else [],
                    recorded_at=row.recorded_at,
                )
                for row in rows
            ],
        )
        self.cache.set_json(
            cache_key,
            response.model_dump(mode="json"),
            ttl_seconds=self.settings.cache_opportunities_ttl_seconds,
            registry_key="vs:registry:opportunities",
        )
        return response

    def get_opportunity_history(
        self,
        item_type_id: int,
        source_region_id: int | None,
        destination_region_id: int | None,
        limit: int,
    ) -> OpportunityHistoryResponse:
        item_type = self.session.get(ItemType, item_type_id)
        if item_type is None:
            raise ValueError("Item type not found")
        rows = self.opportunity_repository.get_opportunity_history(
            item_type_id=item_type_id,
            source_region_id=source_region_id,
            destination_region_id=destination_region_id,
            limit=limit,
        )
        return OpportunityHistoryResponse(
            item_type_id=item_type_id,
            source_region_id=source_region_id,
            destination_region_id=destination_region_id,
            total=len(rows),
            items=[
                OpportunityHistoryRow(
                    snapshot_id=row.snapshot_id,
                    estimated_profit=row.estimated_profit,
                    margin_percent=row.margin_percent,
                    available_volume=row.available_volume,
                    confidence_score=row.confidence_score,
                    composite_score=row.analytics.composite_score if row.analytics else None,
                    recorded_at=row.recorded_at,
                )
                for row in rows
            ],
        )

    def _compute_item_opportunity(
        self,
        item_summaries: list[MarketOrdersSummary],
        snapshot_id: int,
        fees: FeeAssumptions,
        min_profit_per_unit: Decimal,
    ) -> TradeOpportunity | None:
        buy_candidates = [
            row for row in item_summaries if row.sell_price_min is not None and row.sell_volume > 0
        ]
        sell_candidates = [
            row for row in item_summaries if row.buy_price_max is not None and row.buy_volume > 0
        ]
        if not buy_candidates or not sell_candidates:
            return None

        cheapest_source = min(buy_candidates, key=lambda row: row.sell_price_min)
        best_destination = max(sell_candidates, key=lambda row: row.buy_price_max)

        if cheapest_source.station_or_hub_id == best_destination.station_or_hub_id:
            alternative_destinations = [
                row
                for row in sell_candidates
                if row.station_or_hub_id != cheapest_source.station_or_hub_id
            ]
            if not alternative_destinations:
                return None
            best_destination = max(alternative_destinations, key=lambda row: row.buy_price_max)

        gross_margin = best_destination.buy_price_max - cheapest_source.sell_price_min
        net_margin = gross_margin - self._fee_cost(
            cheapest_source.sell_price_min, best_destination.buy_price_max, fees
        )

        if net_margin < min_profit_per_unit:
            return None

        available_volume = min(cheapest_source.sell_volume, best_destination.buy_volume)
        if available_volume <= 0:
            return None

        margin_percent = self._percent(net_margin, cheapest_source.sell_price_min)
        estimated_profit = (net_margin * Decimal(available_volume)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        confidence_score = self._confidence_score(available_volume, margin_percent)

        return TradeOpportunity(
            snapshot_id=snapshot_id,
            item_type_id=cheapest_source.item_type_id,
            source_station_id=cheapest_source.station_or_hub_id,
            destination_station_id=best_destination.station_or_hub_id,
            buy_price=cheapest_source.sell_price_min,
            sell_price=best_destination.buy_price_max,
            gross_margin=gross_margin.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            margin_percent=margin_percent,
            estimated_profit=estimated_profit,
            available_volume=available_volume,
            confidence_score=confidence_score,
        )

    def _fee_cost(self, buy_price: Decimal, sell_price: Decimal, fees: FeeAssumptions) -> Decimal:
        broker_fee = buy_price * (fees.broker_fee_percent / Decimal("100"))
        transaction_tax = sell_price * (fees.transaction_tax_percent / Decimal("100"))
        hauling_buffer = buy_price * (fees.hauling_buffer_percent / Decimal("100"))
        return (broker_fee + transaction_tax + hauling_buffer).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def _percent(self, value: Decimal, base: Decimal) -> Decimal:
        if base <= 0:
            return Decimal("0.0000")
        return ((value / base) * Decimal("100")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _confidence_score(self, available_volume: int, margin_percent: Decimal) -> Decimal:
        volume_factor = min(Decimal(available_volume) / Decimal("1000"), Decimal("1")) * Decimal(
            "60"
        )
        margin_factor = min(
            max(margin_percent, Decimal("0")) / Decimal("10"), Decimal("1")
        ) * Decimal("40")
        return (volume_factor + margin_factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _daily_volume_estimate(self, row: TradeOpportunity) -> Decimal | None:
        summaries = self.opportunity_repository.get_snapshot_summaries(row.snapshot_id)
        source_summary = None
        destination_summary = None
        for summary in summaries:
            if summary.item_type_id != row.item_type_id:
                continue
            if summary.station_or_hub_id == row.source_station_id:
                source_summary = summary
            if summary.station_or_hub_id == row.destination_station_id:
                destination_summary = summary
        values = [
            value
            for value in [
                getattr(source_summary, "daily_volume_estimate", None),
                getattr(destination_summary, "daily_volume_estimate", None),
            ]
            if value is not None
        ]
        if not values:
            return None
        return min(values)
