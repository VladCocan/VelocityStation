from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.repositories.market_repository import MarketRepository
from app.schemas.admin import (
    EsiConfigCheckResponse,
    EsiStatusResponse,
    LiveIngestRequest,
    LiveIngestResponse,
)
from app.schemas.market import IngestMarketRequest
from app.schemas.opportunity import RecomputeOpportunitiesRequest
from app.services.ingestion_service import IngestionService
from app.services.opportunity_service import OpportunityService
from app.services.providers.esi_client import EsiClient
from app.services.providers.esi_market_provider import EsiMarketProvider


class EsiAdminService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.settings = get_settings()
        self.repository = MarketRepository(session)

    def get_config_check(self) -> EsiConfigCheckResponse:
        configured_region_ids = self.settings.parsed_esi_region_ids()
        configured_region_names = self.settings.parsed_esi_region_names()
        configured_item_type_ids = self.settings.parsed_esi_item_type_ids()
        fallback_item_type_count = len(
            self.repository.list_active_item_types(limit=self.settings.esi_batch_size)
        )
        issues: list[str] = []

        if not configured_region_ids and not configured_region_names:
            issues.append("Configure ESI_REGION_IDS or ESI_REGION_NAMES for live ingestion.")

        if not configured_item_type_ids and fallback_item_type_count == 0:
            issues.append(
                "Configure ESI_ITEM_TYPE_IDS or seed active item types before running live ingestion."
            )

        return EsiConfigCheckResponse(
            selected_provider=self.settings.market_data_provider,
            live_ready=not issues,
            issues=issues,
            configured_region_ids=configured_region_ids,
            configured_region_names=configured_region_names,
            configured_item_type_ids=configured_item_type_ids,
            fallback_item_type_count=fallback_item_type_count,
            item_source="config" if configured_item_type_ids else "database" if fallback_item_type_count else "none",
            ingestion_mode=self.settings.esi_ingestion_mode,
            max_pages=self.settings.esi_max_pages,
            batch_size=self.settings.esi_batch_size,
        )

    def get_status(self) -> EsiStatusResponse:
        client = EsiClient(self.settings)
        connectivity = client.check_connectivity()
        return EsiStatusResponse(
            selected_provider=self.settings.market_data_provider,
            base_url=self.settings.esi_base_url,
            user_agent=self.settings.esi_user_agent,
            timeout_seconds=self.settings.esi_timeout_seconds,
            connectivity_ok=connectivity["connectivity_ok"],
            status_code=connectivity.get("status_code"),
            status_message=connectivity["status_message"],
        )

    def ingest_live_market(self, payload: LiveIngestRequest) -> LiveIngestResponse:
        provider = EsiMarketProvider(self.settings)
        ingest_service = IngestionService(self.session, provider=provider)
        ingest_response = ingest_service.ingest_market_data(
            IngestMarketRequest(provider="esi", item_type_ids=payload.item_type_ids)
        )

        opportunities_created: int | None = None
        if payload.recompute:
            opportunity_service = OpportunityService(self.session)
            recompute_response = opportunity_service.recompute_opportunities(
                RecomputeOpportunitiesRequest(
                    snapshot_id=ingest_response.snapshot_id,
                    fees=payload.fees,
                    min_profit_per_unit=payload.min_profit_per_unit,
                )
            )
            opportunities_created = recompute_response.opportunities_created

        return LiveIngestResponse(
            provider="esi",
            ingested_at=datetime.now(UTC),
            ingest=ingest_response,
            opportunities_created=opportunities_created,
        )