from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.models.alert_rule import AlertRule
from app.models.generated_alert import GeneratedAlert
from app.schemas.alerts import AlertRuleCreate, AlertRuleUpdate


class AlertRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_alert_rules(self, owner_user_id: int, scope_type: str) -> list[AlertRule]:
        query = (
            select(AlertRule)
            .where(AlertRule.scope_type == scope_type, AlertRule.owner_user_id == owner_user_id)
            .order_by(AlertRule.updated_at.desc(), AlertRule.id.desc())
        )
        return list(self.session.scalars(query).all())

    def list_enabled_alert_rules(self, owner_user_id: int, scope_type: str) -> list[AlertRule]:
        query = (
            select(AlertRule)
            .where(
                AlertRule.scope_type == scope_type,
                AlertRule.owner_user_id == owner_user_id,
                AlertRule.is_enabled.is_(True),
            )
            .order_by(AlertRule.updated_at.desc(), AlertRule.id.desc())
        )
        return list(self.session.scalars(query).all())

    def get_alert_rule(self, rule_id: int, owner_user_id: int) -> AlertRule | None:
        return self.session.scalar(
            select(AlertRule).where(AlertRule.id == rule_id, AlertRule.owner_user_id == owner_user_id)
        )

    def create_alert_rule(self, owner_user_id: int, payload: AlertRuleCreate) -> AlertRule:
        rule = AlertRule(
            owner_user_id=owner_user_id,
            name=payload.name,
            is_enabled=payload.is_enabled,
            scope_type=payload.scope_type,
            rule_json=payload.rule_json.model_dump(mode="json", exclude_none=True),
        )
        self.session.add(rule)
        self._commit()
        return self.get_alert_rule(rule.id, owner_user_id) or rule

    def update_alert_rule(self, rule: AlertRule, payload: AlertRuleUpdate) -> AlertRule:
        if payload.name is not None:
            rule.name = payload.name
        if payload.is_enabled is not None:
            rule.is_enabled = payload.is_enabled
        if payload.scope_type is not None:
            rule.scope_type = payload.scope_type
        if payload.rule_json is not None:
            rule.rule_json = payload.rule_json.model_dump(mode="json", exclude_none=True)
        self._commit()
        return self.get_alert_rule(rule.id, rule.owner_user_id or 0) or rule

    def delete_alert_rule(self, rule: AlertRule) -> None:
        self.session.delete(rule)
        self._commit()

    def list_generated_alerts(
        self,
        owner_user_id: int,
        scope_type: str,
        unread_only: bool,
        limit: int,
        offset: int,
    ) -> tuple[int, list[GeneratedAlert]]:
        query = (
            select(GeneratedAlert)
            .where(
                GeneratedAlert.scope_type == scope_type,
                GeneratedAlert.owner_user_id == owner_user_id,
            )
            .options(
                joinedload(GeneratedAlert.alert_rule),
                joinedload(GeneratedAlert.item_type),
                joinedload(GeneratedAlert.source_region),
                joinedload(GeneratedAlert.target_region),
            )
            .order_by(GeneratedAlert.triggered_at.desc(), GeneratedAlert.id.desc())
        )
        if unread_only:
            query = query.where(GeneratedAlert.is_read.is_(False))

        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(self.session.scalars(query.offset(offset).limit(limit)).unique().all())
        return total, rows

    def get_generated_alert(self, alert_id: int, owner_user_id: int) -> GeneratedAlert | None:
        query = (
            select(GeneratedAlert)
            .where(GeneratedAlert.id == alert_id, GeneratedAlert.owner_user_id == owner_user_id)
            .options(
                joinedload(GeneratedAlert.alert_rule),
                joinedload(GeneratedAlert.item_type),
                joinedload(GeneratedAlert.source_region),
                joinedload(GeneratedAlert.target_region),
            )
        )
        return self.session.scalars(query).unique().first()

    def update_generated_alert_read_state(
        self,
        generated_alert: GeneratedAlert,
        is_read: bool,
    ) -> GeneratedAlert:
        generated_alert.is_read = is_read
        self._commit()
        return self.get_generated_alert(generated_alert.id, generated_alert.owner_user_id or 0) or generated_alert

    def mark_all_read(self, owner_user_id: int, scope_type: str) -> int:
        try:
            result = self.session.execute(
                update(GeneratedAlert)
                .where(
                    GeneratedAlert.scope_type == scope_type,
                    GeneratedAlert.owner_user_id == owner_user_id,
                    GeneratedAlert.is_read.is_(False),
                )
                .values(is_read=True)
            )
            self.session.commit()
            return result.rowcount or 0
        except Exception:
            self.session.rollback()
            raise

    def persist_evaluation_results(
        self,
        rules: Sequence[AlertRule],
        generated_alerts: Sequence[GeneratedAlert],
        evaluated_at: datetime,
    ) -> tuple[int, int]:
        for rule in rules:
            rule.last_evaluated_at = evaluated_at

        pending_by_key: dict[str, GeneratedAlert] = {}
        for generated_alert in generated_alerts:
            pending_by_key.setdefault(generated_alert.dedupe_key, generated_alert)

        dedupe_keys = list(pending_by_key.keys())
        existing_keys: set[str] = set()
        if dedupe_keys:
            existing_keys = set(
                self.session.scalars(
                    select(GeneratedAlert.dedupe_key).where(GeneratedAlert.dedupe_key.in_(dedupe_keys))
                ).all()
            )

        created = 0
        deduped = len(existing_keys)
        for dedupe_key, generated_alert in pending_by_key.items():
            if dedupe_key in existing_keys:
                continue
            self.session.add(generated_alert)
            created += 1

        self._commit()
        return created, deduped

    def _commit(self) -> None:
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise