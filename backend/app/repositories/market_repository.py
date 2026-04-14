from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Select, desc, select
from sqlalchemy.orm import Session, joinedload

from app.models.item_type import ItemType
from app.models.market_orders_summary import MarketOrdersSummary
from app.models.market_snapshot import MarketSnapshot
from app.models.region import Region
from app.models.station_or_hub import StationOrHub
from app.schemas.provider import (
    MockMarketBatch,
    MockMarketOrderSummary,
    MockMarketStation,
    MockRegionBatch,
)


class MarketRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_or_create_region(self, region_payload: MockRegionBatch) -> Region:
        region = self.session.scalar(
            select(Region).where(Region.eve_region_id == region_payload.eve_region_id)
        )
        if region is None:
            region = Region(eve_region_id=region_payload.eve_region_id, name=region_payload.name)
            self.session.add(region)
            self.session.flush()
        else:
            region.name = region_payload.name
        return region

    def get_or_create_station(
        self, station_payload: MockMarketStation, region_id: int
    ) -> StationOrHub:
        station = self.session.scalar(
            select(StationOrHub).where(
                StationOrHub.eve_location_id == station_payload.eve_location_id
            )
        )
        if station is None:
            station = StationOrHub(
                eve_location_id=station_payload.eve_location_id,
                region_id=region_id,
                name=station_payload.name,
                system_name=station_payload.system_name,
                station_type=station_payload.station_type,
                is_trade_hub=station_payload.is_trade_hub,
            )
            self.session.add(station)
            self.session.flush()
        else:
            station.region_id = region_id
            station.name = station_payload.name
            station.system_name = station_payload.system_name
            station.station_type = station_payload.station_type
            station.is_trade_hub = station_payload.is_trade_hub
        return station

    def get_or_create_item_type(self, summary_payload: MockMarketOrderSummary) -> ItemType:
        item = self.session.scalar(
            select(ItemType).where(ItemType.eve_type_id == summary_payload.eve_type_id)
        )
        if item is None:
            item = ItemType(
                eve_type_id=summary_payload.eve_type_id,
                name=summary_payload.item_name,
                group_name=summary_payload.group_name,
                category_name=summary_payload.category_name,
                volume_m3=summary_payload.volume_m3,
                packaged_volume_m3=summary_payload.packaged_volume_m3,
                is_active=True,
            )
            self.session.add(item)
            self.session.flush()
        else:
            item.name = summary_payload.item_name
            item.group_name = summary_payload.group_name
            item.category_name = summary_payload.category_name
            item.volume_m3 = summary_payload.volume_m3
            item.packaged_volume_m3 = summary_payload.packaged_volume_m3
            item.is_active = True
        return item

    def create_snapshot(
        self, source: str, snapshot_at: datetime, region_id: int | None, notes: str
    ) -> MarketSnapshot:
        snapshot = MarketSnapshot(
            source=source,
            snapshot_at=snapshot_at,
            region_id=region_id,
            notes=notes,
        )
        self.session.add(snapshot)
        self.session.flush()
        return snapshot

    def create_market_summary(
        self,
        snapshot_id: int,
        station_id: int,
        item_id: int,
        summary_payload: MockMarketOrderSummary,
    ) -> MarketOrdersSummary:
        spread_absolute = None
        spread_percent = None
        if summary_payload.sell_price_min is not None and summary_payload.buy_price_max is not None:
            spread_absolute = summary_payload.sell_price_min - summary_payload.buy_price_max
            if summary_payload.buy_price_max > Decimal("0"):
                spread_percent = (spread_absolute / summary_payload.buy_price_max) * Decimal("100")

        market_summary = MarketOrdersSummary(
            snapshot_id=snapshot_id,
            station_or_hub_id=station_id,
            item_type_id=item_id,
            buy_price_max=summary_payload.buy_price_max,
            sell_price_min=summary_payload.sell_price_min,
            buy_volume=summary_payload.buy_volume,
            sell_volume=summary_payload.sell_volume,
            daily_volume_estimate=summary_payload.daily_volume_estimate,
            spread_absolute=spread_absolute,
            spread_percent=spread_percent,
        )
        self.session.add(market_summary)
        return market_summary

    def ingest_market_batch(self, batch: MockMarketBatch) -> tuple[MarketSnapshot, int, int, int]:
        try:
            region = self.get_or_create_region(batch.region)
            snapshot = self.create_snapshot(
                source=batch.source,
                snapshot_at=batch.snapshot_at,
                region_id=region.id,
                notes=batch.notes,
            )

            station_count = 0
            item_ids: set[int] = set()
            summary_count = 0

            for station_payload in batch.stations:
                station_region_payload = station_payload.region or batch.region
                station_region = self.get_or_create_region(station_region_payload)
                station = self.get_or_create_station(station_payload, station_region.id)
                station_count += 1
                for summary_payload in station_payload.order_summaries:
                    item = self.get_or_create_item_type(summary_payload)
                    item_ids.add(item.id)
                    self.create_market_summary(snapshot.id, station.id, item.id, summary_payload)
                    summary_count += 1

            self.session.commit()
            self.session.refresh(snapshot)
            return snapshot, station_count, len(item_ids), summary_count
        except Exception:
            self.session.rollback()
            raise

    def latest_snapshot_query(self) -> Select[tuple[MarketSnapshot]]:
        return (
            select(MarketSnapshot)
            .options(
                joinedload(MarketSnapshot.region),
                joinedload(MarketSnapshot.market_order_summaries).joinedload(
                    MarketOrdersSummary.item_type
                ),
                joinedload(MarketSnapshot.market_order_summaries).joinedload(
                    MarketOrdersSummary.station_or_hub
                ),
            )
            .order_by(desc(MarketSnapshot.snapshot_at), desc(MarketSnapshot.id))
        )

    def get_latest_snapshot(self) -> MarketSnapshot | None:
        return self.session.scalars(self.latest_snapshot_query()).unique().first()

    def get_snapshot_by_id(self, snapshot_id: int) -> MarketSnapshot | None:
        query = self.latest_snapshot_query().where(MarketSnapshot.id == snapshot_id)
        return self.session.scalars(query).unique().first()

    def list_regions(self, search: str | None, limit: int) -> list[Region]:
        query = select(Region).order_by(Region.name.asc()).limit(limit)
        if search:
            query = query.where(Region.name.ilike(f"%{search}%"))
        return list(self.session.scalars(query).all())

    def list_item_types(self, search: str | None, limit: int) -> list[ItemType]:
        query = (
            select(ItemType)
            .where(ItemType.is_active.is_(True))
            .order_by(ItemType.name.asc())
            .limit(limit)
        )
        if search:
            query = query.where(ItemType.name.ilike(f"%{search}%"))
        return list(self.session.scalars(query).all())

    def get_item_type_by_id(self, item_type_id: int) -> ItemType | None:
        return self.session.scalar(select(ItemType).where(ItemType.id == item_type_id))

    def list_active_item_types(self, limit: int) -> list[ItemType]:
        query = (
            select(ItemType)
            .where(ItemType.is_active.is_(True))
            .order_by(ItemType.name.asc())
            .limit(limit)
        )
        return list(self.session.scalars(query).all())
