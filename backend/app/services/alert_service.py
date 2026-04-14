from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256

from sqlalchemy.orm import Session

from app.models.generated_alert import GeneratedAlert
from app.models.user import User
from app.repositories.alert_repository import AlertRepository
from app.repositories.opportunity_repository import OpportunityRepository
from app.schemas.alerts import (
    AlertReadResponse,
    AlertRuleConditions,
    AlertRuleCreate,
    AlertRuleListResponse,
    AlertRuleResponse,
    AlertRuleUpdate,
    EvaluateAlertsRequest,
    EvaluateAlertsResponse,
    GeneratedAlertListResponse,
    GeneratedAlertPayload,
    GeneratedAlertResponse,
    MarkAllAlertsReadResponse,
)
from app.schemas.watchlist import DEFAULT_SCOPE_TYPE
from app.services.billing_service import BillingService


class AlertService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.alert_repository = AlertRepository(session)
        self.opportunity_repository = OpportunityRepository(session)
        self.billing = BillingService(session)

    def list_rules(self, user: User, scope_type: str = DEFAULT_SCOPE_TYPE) -> AlertRuleListResponse:
        rules = self.alert_repository.list_alert_rules(user.id, scope_type)
        return AlertRuleListResponse(
            total=len(rules),
            items=[self._to_rule_response(rule) for rule in rules],
        )

    def get_rule(self, user: User, rule_id: int) -> AlertRuleResponse:
        rule = self.alert_repository.get_alert_rule(rule_id, user.id)
        if rule is None:
            raise ValueError("Alert rule not found")
        return self._to_rule_response(rule)

    def create_rule(self, user: User, payload: AlertRuleCreate) -> AlertRuleResponse:
        current_count = len(self.alert_repository.list_alert_rules(user.id, payload.scope_type))
        self.billing.enforce_feature_limit(user, "alert_rules", current_count)
        return self._to_rule_response(self.alert_repository.create_alert_rule(user.id, payload))

    def update_rule(self, user: User, rule_id: int, payload: AlertRuleUpdate) -> AlertRuleResponse:
        rule = self.alert_repository.get_alert_rule(rule_id, user.id)
        if rule is None:
            raise ValueError("Alert rule not found")
        return self._to_rule_response(self.alert_repository.update_alert_rule(rule, payload))

    def delete_rule(self, user: User, rule_id: int) -> None:
        rule = self.alert_repository.get_alert_rule(rule_id, user.id)
        if rule is None:
            raise ValueError("Alert rule not found")
        self.alert_repository.delete_alert_rule(rule)

    def list_alerts(
        self,
        user: User,
        scope_type: str = DEFAULT_SCOPE_TYPE,
        unread_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> GeneratedAlertListResponse:
        total, alerts = self.alert_repository.list_generated_alerts(
            owner_user_id=user.id,
            scope_type=scope_type,
            unread_only=unread_only,
            limit=limit,
            offset=offset,
        )
        return GeneratedAlertListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=[self._to_generated_alert_response(alert) for alert in alerts],
        )

    def mark_alert_read(self, user: User, alert_id: int, is_read: bool) -> AlertReadResponse:
        generated_alert = self.alert_repository.get_generated_alert(alert_id, user.id)
        if generated_alert is None:
            raise ValueError("Generated alert not found")
        updated_alert = self.alert_repository.update_generated_alert_read_state(generated_alert, is_read)
        return AlertReadResponse(id=updated_alert.id, is_read=updated_alert.is_read)

    def mark_all_read(self, user: User, scope_type: str) -> MarkAllAlertsReadResponse:
        updated = self.alert_repository.mark_all_read(user.id, scope_type)
        return MarkAllAlertsReadResponse(scope_type=scope_type, updated=updated)

    def evaluate_alerts(self, user: User, request: EvaluateAlertsRequest) -> EvaluateAlertsResponse:
        return self.evaluate_alerts_for_scope(user, request.snapshot_id, request.scope_type)

    def evaluate_alerts_for_scope(
        self,
        user: User,
        snapshot_id: int | None,
        scope_type: str,
    ) -> EvaluateAlertsResponse:
        selected_snapshot_id = snapshot_id or self.opportunity_repository.get_latest_opportunity_snapshot_id()
        if selected_snapshot_id is None:
            raise ValueError("No computed trade opportunities available for alert evaluation")

        rules = self.alert_repository.list_enabled_alert_rules(user.id, scope_type)
        evaluated_at = datetime.now(UTC)
        if not rules:
            return EvaluateAlertsResponse(
                snapshot_id=selected_snapshot_id,
                evaluated_rules=0,
                generated_alerts=0,
                deduped_alerts=0,
                evaluated_at=evaluated_at,
            )

        opportunities = self.opportunity_repository.get_snapshot_opportunities_for_evaluation(
            selected_snapshot_id
        )
        summaries = self.opportunity_repository.get_snapshot_summaries(selected_snapshot_id)
        summary_map = {
            (summary.item_type_id, summary.station_or_hub_id): summary for summary in summaries
        }

        generated_alerts: list[GeneratedAlert] = []
        for rule in rules:
            conditions = AlertRuleConditions.model_validate(rule.rule_json)
            for opportunity in opportunities:
                metrics = self._build_metrics(opportunity, summary_map)
                if not self._matches_rule(conditions, metrics):
                    continue

                payload = GeneratedAlertPayload(
                    item_name=opportunity.item_type.name,
                    source_station_name=opportunity.source_station.name,
                    destination_station_name=opportunity.destination_station.name,
                    source_region_name=metrics["source_region_name"],
                    target_region_name=metrics["target_region_name"],
                    estimated_profit=metrics["estimated_profit"],
                    margin_percent=metrics["margin_percent"],
                    capital_required=metrics["capital_required"],
                    daily_volume_estimate=metrics["daily_volume_estimate"],
                    profit_per_m3=metrics["profit_per_m3"],
                )
                generated_alerts.append(
                    GeneratedAlert(
                        owner_user_id=user.id,
                        alert_rule_id=rule.id,
                        snapshot_id=selected_snapshot_id,
                        item_type_id=opportunity.item_type_id,
                        source_region_id=metrics["source_region_id"],
                        target_region_id=metrics["target_region_id"],
                        scope_type=rule.scope_type,
                        payload_json=payload.model_dump(mode="json", exclude_none=True),
                        dedupe_key=self._build_dedupe_key(
                            rule.id,
                            selected_snapshot_id,
                            opportunity.item_type_id,
                            metrics["source_region_id"],
                            metrics["target_region_id"],
                        ),
                    )
                )

        created, deduped = self.alert_repository.persist_evaluation_results(
            rules=rules,
            generated_alerts=generated_alerts,
            evaluated_at=evaluated_at,
        )
        return EvaluateAlertsResponse(
            snapshot_id=selected_snapshot_id,
            evaluated_rules=len(rules),
            generated_alerts=created,
            deduped_alerts=deduped,
            evaluated_at=evaluated_at,
        )

    def _to_rule_response(self, rule) -> AlertRuleResponse:
        return AlertRuleResponse(
            id=rule.id,
            name=rule.name,
            is_enabled=rule.is_enabled,
            scope_type=rule.scope_type,
            rule_json=AlertRuleConditions.model_validate(rule.rule_json),
            last_evaluated_at=rule.last_evaluated_at,
            created_at=rule.created_at,
            updated_at=rule.updated_at,
        )

    def _to_generated_alert_response(self, generated_alert) -> GeneratedAlertResponse:
        return GeneratedAlertResponse(
            id=generated_alert.id,
            alert_rule_id=generated_alert.alert_rule_id,
            alert_rule_name=generated_alert.alert_rule.name,
            snapshot_id=generated_alert.snapshot_id,
            item_type_id=generated_alert.item_type_id,
            item_name=generated_alert.item_type.name,
            source_region_id=generated_alert.source_region_id,
            source_region_name=generated_alert.source_region.name if generated_alert.source_region else None,
            target_region_id=generated_alert.target_region_id,
            target_region_name=generated_alert.target_region.name if generated_alert.target_region else None,
            payload_json=GeneratedAlertPayload.model_validate(generated_alert.payload_json),
            triggered_at=generated_alert.triggered_at,
            is_read=generated_alert.is_read,
        )

    def _build_metrics(self, opportunity, summary_map: dict[tuple[int, int], object]) -> dict[str, object]:
        source_summary = summary_map.get((opportunity.item_type_id, opportunity.source_station_id))
        destination_summary = summary_map.get((opportunity.item_type_id, opportunity.destination_station_id))
        volume_m3 = opportunity.item_type.volume_m3 or Decimal("0")
        capital_required = (opportunity.buy_price * Decimal(opportunity.available_volume)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        daily_volume_estimate = self._route_daily_volume(source_summary, destination_summary)
        profit_per_m3 = None
        total_m3 = Decimal(opportunity.available_volume) * Decimal(volume_m3)
        if total_m3 > 0:
            profit_per_m3 = (opportunity.estimated_profit / total_m3).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        return {
            "estimated_profit": opportunity.estimated_profit,
            "margin_percent": opportunity.margin_percent,
            "capital_required": capital_required,
            "daily_volume_estimate": daily_volume_estimate,
            "profit_per_m3": profit_per_m3,
            "item_type_id": opportunity.item_type_id,
            "source_region_id": opportunity.source_station.region_id,
            "target_region_id": opportunity.destination_station.region_id,
            "source_region_name": opportunity.source_station.region.name
            if opportunity.source_station.region
            else None,
            "target_region_name": opportunity.destination_station.region.name
            if opportunity.destination_station.region
            else None,
        }

    def _matches_rule(self, conditions: AlertRuleConditions, metrics: dict[str, object]) -> bool:
        estimated_profit = metrics["estimated_profit"]
        margin_percent = metrics["margin_percent"]
        capital_required = metrics["capital_required"]
        daily_volume_estimate = metrics["daily_volume_estimate"]
        profit_per_m3 = metrics["profit_per_m3"]
        item_type_id = metrics["item_type_id"]
        source_region_id = metrics["source_region_id"]
        target_region_id = metrics["target_region_id"]

        if conditions.min_estimated_profit is not None and estimated_profit < conditions.min_estimated_profit:
            return False
        if conditions.min_margin_percent is not None and margin_percent < conditions.min_margin_percent:
            return False
        if conditions.max_capital_required is not None and capital_required > conditions.max_capital_required:
            return False
        if conditions.min_daily_volume is not None:
            if daily_volume_estimate is None or daily_volume_estimate < conditions.min_daily_volume:
                return False
        if conditions.min_profit_per_m3 is not None:
            if profit_per_m3 is None or profit_per_m3 < conditions.min_profit_per_m3:
                return False
        if conditions.item_type_ids and item_type_id not in conditions.item_type_ids:
            return False
        if conditions.source_region_id is not None and source_region_id != conditions.source_region_id:
            return False
        if conditions.target_region_id is not None and target_region_id != conditions.target_region_id:
            return False
        return True

    def _route_daily_volume(self, source_summary, destination_summary) -> Decimal | None:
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

    def _build_dedupe_key(
        self,
        rule_id: int,
        snapshot_id: int,
        item_type_id: int,
        source_region_id: int | None,
        target_region_id: int | None,
    ) -> str:
        raw_value = json.dumps(
            {
                "rule_id": rule_id,
                "snapshot_id": snapshot_id,
                "item_type_id": item_type_id,
                "source_region_id": source_region_id,
                "target_region_id": target_region_id,
            },
            sort_keys=True,
        )
        return sha256(raw_value.encode("utf-8")).hexdigest()