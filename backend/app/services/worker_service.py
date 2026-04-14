from __future__ import annotations

import signal
from threading import Event

from sqlalchemy import select

from app.config.settings import Settings, get_settings
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.user import User
from app.schemas.market import IngestMarketRequest
from app.schemas.opportunity import FeeAssumptions, RecomputeOpportunitiesRequest
from app.services.alert_service import AlertService
from app.services.analytics_service import AnalyticsService
from app.services.character_service import CharacterService
from app.services.ingestion_service import IngestionService
from app.services.notification_service import NotificationService
from app.services.opportunity_service import OpportunityService


class WorkerService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.logger = get_logger(__name__)
        self._stop_event = Event()

    def install_signal_handlers(self) -> None:
        signal.signal(signal.SIGINT, self._handle_stop_signal)
        signal.signal(signal.SIGTERM, self._handle_stop_signal)

    def run_forever(self) -> None:
        self.install_signal_handlers()
        cycle_number = 0
        self.logger.info(
            f"worker.started poll_interval_seconds={self.settings.worker_poll_interval_seconds} provider={self.settings.worker_provider}"
        )

        while not self._stop_event.is_set():
            cycle_number += 1
            try:
                self.run_cycle(cycle_number)
            except Exception as exc:
                self.logger.exception(f"worker.cycle.failed cycle={cycle_number} error={exc}")

            if self._stop_event.wait(self.settings.worker_poll_interval_seconds):
                break

        self.logger.info("worker.stopped")

    def run_cycle(self, cycle_number: int) -> None:
        seed = self.settings.worker_seed_start + cycle_number - 1
        with SessionLocal() as session:
            ingestion_service = IngestionService(session)
            ingestion_result = ingestion_service.ingest_market_data(
                IngestMarketRequest(provider=self.settings.worker_provider, seed=seed)
            )

            opportunity_service = OpportunityService(session)
            recompute_result = opportunity_service.recompute_opportunities(
                RecomputeOpportunitiesRequest(
                    snapshot_id=ingestion_result.snapshot_id,
                    fees=FeeAssumptions(
                        broker_fee_percent=self.settings.worker_broker_fee_percent,
                        transaction_tax_percent=self.settings.worker_transaction_tax_percent,
                        hauling_buffer_percent=self.settings.worker_hauling_buffer_percent,
                    ),
                    min_profit_per_unit=self.settings.worker_min_profit_per_unit,
                )
            )

            analytics_records = AnalyticsService(session).compute_snapshot_analytics(
                ingestion_result.snapshot_id
            )

            synced_characters = 0
            queued_notifications = 0
            delivered_notifications = 0
            active_users = list(session.scalars(select(User).where(User.is_active.is_(True))).all())

            if self.settings.worker_character_sync_enabled:
                character_service = CharacterService(session)
                for user in active_users:
                    try:
                        synced_characters += sum(
                            result.records_synced
                            for result in character_service.sync_wallet(user)
                            + character_service.sync_orders(user)
                            + character_service.sync_assets(user)
                        )
                    except ValueError:
                        continue

            generated_alerts = 0
            if self.settings.worker_alert_evaluation_enabled:
                alert_service = AlertService(session)
                for user in active_users:
                    alert_result = alert_service.evaluate_alerts_for_scope(
                        user=user,
                        snapshot_id=ingestion_result.snapshot_id,
                        scope_type=self.settings.default_scope_type,
                    )
                    generated_alerts += alert_result.generated_alerts

            if self.settings.worker_notifications_enabled:
                notification_service = NotificationService(session)
                for user in active_users:
                    queued_notifications += notification_service.queue_alert_notifications_for_user(user)
                delivered_notifications = notification_service.process_pending_deliveries().delivered

        self.logger.info(
            "worker.cycle.completed "
            f"cycle={cycle_number} seed={seed} snapshot_id={ingestion_result.snapshot_id} "
            f"opportunities_created={recompute_result.opportunities_created} "
            f"analytics_records={analytics_records} synced_characters={synced_characters} "
            f"generated_alerts={generated_alerts} queued_notifications={queued_notifications} "
            f"delivered_notifications={delivered_notifications}"
        )

    def stop(self) -> None:
        self._stop_event.set()

    def _handle_stop_signal(self, signum: int, _frame: object) -> None:
        self.logger.info(f"worker.signal.received signum={signum}")
        self.stop()
