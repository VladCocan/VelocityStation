from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models.opportunity_analytics import OpportunityAnalytics
from app.repositories.opportunity_repository import OpportunityRepository


class AnalyticsService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = OpportunityRepository(session)

    def compute_snapshot_analytics(self, snapshot_id: int) -> int:
        opportunities = self.repository.get_snapshot_opportunities_for_evaluation(snapshot_id)
        summaries = self.repository.get_snapshot_summaries(snapshot_id)
        summary_map = {
            (summary.item_type_id, summary.station_or_hub_id): summary for summary in summaries
        }

        analytics_rows: list[OpportunityAnalytics] = []
        for opportunity in opportunities:
            previous = self.repository.get_recent_route_history(
                item_type_id=opportunity.item_type_id,
                source_station_id=opportunity.source_station_id,
                destination_station_id=opportunity.destination_station_id,
                limit=4,
                exclude_snapshot_id=snapshot_id,
            )
            source_summary = summary_map.get((opportunity.item_type_id, opportunity.source_station_id))
            destination_summary = summary_map.get(
                (opportunity.item_type_id, opportunity.destination_station_id)
            )
            analytics_rows.append(
                OpportunityAnalytics(
                    trade_opportunity_id=opportunity.id,
                    snapshot_id=snapshot_id,
                    trend_percent=self._trend_percent(opportunity.estimated_profit, previous),
                    turnover_estimate=(opportunity.buy_price * Decimal(opportunity.available_volume)).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    ),
                    competition_score=self._competition_score(source_summary, destination_summary),
                    stale_score=self._stale_score(previous),
                    volatility_score=self._volatility_score(opportunity.estimated_profit, previous),
                    composite_score=self._composite_score(opportunity),
                    ranking_explanation=self._explanation(opportunity, source_summary, destination_summary, previous),
                    computed_at=datetime.now(UTC),
                )
            )

        return self.repository.replace_snapshot_analytics(snapshot_id, analytics_rows)

    def _trend_percent(self, current_profit: Decimal, previous: list[object]) -> Decimal | None:
        if not previous:
            return None
        baseline = previous[0].estimated_profit
        if baseline == 0:
            return None
        return (((current_profit - baseline) / baseline) * Decimal("100")).quantize(
            Decimal("0.0001"),
            rounding=ROUND_HALF_UP,
        )

    def _competition_score(self, source_summary, destination_summary) -> Decimal:
        spread_inputs = [
            getattr(source_summary, "spread_percent", None),
            getattr(destination_summary, "spread_percent", None),
        ]
        numeric_inputs = [value for value in spread_inputs if value is not None]
        if not numeric_inputs:
            return Decimal("50.00")
        average_spread = sum(numeric_inputs, Decimal("0")) / Decimal(len(numeric_inputs))
        score = Decimal("100") - min(max(average_spread, Decimal("0")), Decimal("100"))
        return score.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _stale_score(self, previous: list[object]) -> Decimal:
        if len(previous) < 2:
            return Decimal("50.00")
        age_factor = min(len(previous), 5) / 5
        score = Decimal(str(100 - (age_factor * 40)))
        return score.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _volatility_score(self, current_profit: Decimal, previous: list[object]) -> Decimal:
        if not previous:
            return Decimal("50.00")
        profits = [current_profit, *[row.estimated_profit for row in previous[:3]]]
        average = sum(profits, Decimal("0")) / Decimal(len(profits))
        if average == 0:
            return Decimal("50.00")
        max_delta = max(abs(value - average) for value in profits)
        score = min((max_delta / abs(average)) * Decimal("100"), Decimal("100"))
        return score.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _composite_score(self, opportunity) -> Decimal:
        confidence = opportunity.confidence_score or Decimal("0")
        margin_component = min(max(opportunity.margin_percent, Decimal("0")), Decimal("25")) * Decimal("2")
        volume_component = min(Decimal(opportunity.available_volume) / Decimal("100"), Decimal("20"))
        score = min(confidence + margin_component + volume_component, Decimal("100"))
        return score.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _explanation(self, opportunity, source_summary, destination_summary, previous: list[object]) -> list[str]:
        notes: list[str] = []
        if opportunity.margin_percent >= Decimal("10"):
            notes.append("High net margin supports the route")
        if opportunity.available_volume >= 1000:
            notes.append("Liquidity is strong enough for scaled execution")
        route_daily_volume = min(
            [
                value
                for value in [
                    getattr(source_summary, "daily_volume_estimate", None),
                    getattr(destination_summary, "daily_volume_estimate", None),
                ]
                if value is not None
            ],
            default=None,
        )
        if route_daily_volume is not None and route_daily_volume >= Decimal("5000"):
            notes.append("Recent market flow suggests reliable turnover")
        if previous:
            notes.append("Historical route data is available for trend comparison")
        if not notes:
            notes.append("This route is ranked on current profit, margin, and volume signals")
        return notes