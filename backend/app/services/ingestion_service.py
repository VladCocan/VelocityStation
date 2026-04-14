from __future__ import annotations

from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.core.logging import get_logger
from app.repositories.market_repository import MarketRepository
from app.schemas.market import (
    IngestMarketRequest,
    IngestMarketResponse,
    ItemListResponse,
    ItemTypeRow,
    LatestSnapshotResponse,
    RegionListResponse,
    RegionRow,
    SnapshotSummaryRow,
)
from app.services.cache_service import CacheService
from app.services.providers.base import MarketDataProvider
from app.services.providers.factory import build_market_data_provider


class IngestionService:
    def __init__(self, session: Session, provider: MarketDataProvider | None = None) -> None:
        self.session = session
        self.settings = get_settings()
        self.repository = MarketRepository(session)
        self.provider = provider
        self.cache = CacheService(self.settings)
        self.logger = get_logger(__name__)

    def ingest_market_data(self, request: IngestMarketRequest) -> IngestMarketResponse:
        provider_name = request.provider or self.settings.market_data_provider
        provider = self.provider or build_market_data_provider(provider_name, self.settings)
        selected_item_type_ids = request.item_type_ids or None
        if provider_name == "esi" and not selected_item_type_ids:
            selected_item_type_ids = self._resolve_live_item_type_ids()

        batch = provider.fetch_market_batch(request, item_type_ids=selected_item_type_ids)
        snapshot, station_count, item_count, summary_count = self.repository.ingest_market_batch(
            batch
        )
        self.cache.invalidate_registered("vs:registry:regions")
        self.cache.invalidate_registered("vs:registry:items")
        self.cache.invalidate_registered("vs:registry:opportunities")
        self.logger.info(
            "market.ingest.completed",
            extra={"status_code": 201},
        )

        return IngestMarketResponse(
            snapshot_id=snapshot.id,
            source=snapshot.source,
            region_name=batch.region.name,
            snapshot_at=snapshot.snapshot_at,
            stations_ingested=station_count,
            item_types_ingested=item_count,
            summaries_ingested=summary_count,
        )

    def ingest_mock_market_data(self, request: IngestMarketRequest) -> IngestMarketResponse:
        return self.ingest_market_data(request)

    def _resolve_live_item_type_ids(self) -> list[int]:
        configured_type_ids = self.settings.parsed_esi_item_type_ids()
        if configured_type_ids:
            return configured_type_ids[: self.settings.esi_batch_size]

        active_items = self.repository.list_active_item_types(limit=self.settings.esi_batch_size)
        return [item.eve_type_id for item in active_items]

    def get_latest_snapshot(self) -> LatestSnapshotResponse | None:
        snapshot = self.repository.get_latest_snapshot()
        if snapshot is None:
            return None

        summaries = [
            SnapshotSummaryRow(
                station_name=summary.station_or_hub.name,
                system_name=summary.station_or_hub.system_name,
                item_name=summary.item_type.name,
                buy_price_max=summary.buy_price_max,
                sell_price_min=summary.sell_price_min,
                spread_percent=summary.spread_percent,
                buy_volume=summary.buy_volume,
                sell_volume=summary.sell_volume,
                daily_volume_estimate=summary.daily_volume_estimate,
            )
            for summary in sorted(
                snapshot.market_order_summaries,
                key=lambda row: (
                    row.station_or_hub.name,
                    row.item_type.name,
                ),
            )
        ]

        return LatestSnapshotResponse(
            snapshot_id=snapshot.id,
            source=snapshot.source,
            region_name=snapshot.region.name if snapshot.region else None,
            snapshot_at=snapshot.snapshot_at,
            notes=snapshot.notes,
            summary_count=len(summaries),
            summaries=summaries,
        )

    def list_regions(self, search: str | None, limit: int) -> RegionListResponse:
        cache_key = self.cache.build_key("regions", {"search": search or "", "limit": limit})
        cached_payload = self.cache.get_json(cache_key)
        if cached_payload is not None:
            return RegionListResponse.model_validate(cached_payload)

        rows = self.repository.list_regions(search=search, limit=limit)
        response = RegionListResponse(
            total=len(rows),
            items=[
                RegionRow(id=row.id, eve_region_id=row.eve_region_id, name=row.name)
                for row in rows
            ],
        )
        self.cache.set_json(
            cache_key,
            response.model_dump(mode="json"),
            ttl_seconds=self.settings.cache_regions_ttl_seconds,
            registry_key="vs:registry:regions",
        )
        return response

    def list_item_types(self, search: str | None, limit: int) -> ItemListResponse:
        cache_key = self.cache.build_key("items", {"search": search or "", "limit": limit})
        cached_payload = self.cache.get_json(cache_key)
        if cached_payload is not None:
            return ItemListResponse.model_validate(cached_payload)

        rows = self.repository.list_item_types(search=search, limit=limit)
        response = ItemListResponse(
            total=len(rows),
            items=[
                ItemTypeRow(
                    id=row.id,
                    eve_type_id=row.eve_type_id,
                    name=row.name,
                    group_name=row.group_name,
                    category_name=row.category_name,
                )
                for row in rows
            ],
        )
        self.cache.set_json(
            cache_key,
            response.model_dump(mode="json"),
            ttl_seconds=self.settings.cache_items_ttl_seconds,
            registry_key="vs:registry:items",
        )
        return response
