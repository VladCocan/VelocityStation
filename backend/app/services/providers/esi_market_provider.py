from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.config.settings import Settings
from app.schemas.market import IngestMarketRequest
from app.schemas.provider import (
    MockMarketBatch,
    MockMarketOrderSummary,
    MockMarketStation,
    MockRegionBatch,
)
from app.services.providers.base import MarketDataProvider
from app.services.providers.esi_client import EsiClient
from app.services.providers.exceptions import ProviderConfigurationError, ProviderUnavailableError


class EsiMarketProvider(MarketDataProvider):
    provider_name = "esi"

    def __init__(self, settings: Settings, client: EsiClient | None = None) -> None:
        self.settings = settings
        self.client = client or EsiClient(settings)

    def fetch_market_batch(
        self,
        request: IngestMarketRequest,
        item_type_ids: list[int] | None = None,
    ) -> MockMarketBatch:
        region_payloads = self._resolve_regions()
        selected_item_type_ids = self._resolve_item_type_ids(item_type_ids or request.item_type_ids)

        station_state: dict[tuple[int, int], dict[str, object]] = {}
        partial_failures: list[str] = []

        for region_payload in region_payloads:
            for type_id in selected_item_type_ids[: self.settings.esi_batch_size]:
                try:
                    type_context = self._get_type_context(type_id)
                    orders = self.client.get_market_orders(
                        region_payload.eve_region_id,
                        type_id,
                        self.settings.esi_max_pages,
                    )
                    history_rows = (
                        self.client.get_market_history(region_payload.eve_region_id, type_id)
                        if self.settings.esi_ingestion_mode == "orders+history"
                        else []
                    )
                except Exception as exc:
                    partial_failures.append(
                        f"region={region_payload.eve_region_id} type_id={type_id} error={exc}"
                    )
                    continue

                if not orders:
                    continue

                daily_volume_estimate = self._daily_volume_estimate(history_rows, orders)
                for order in orders:
                    self._accumulate_order(
                        station_state=station_state,
                        region_payload=region_payload,
                        order=order,
                        type_context=type_context,
                        daily_volume_estimate=daily_volume_estimate,
                    )

        if not station_state:
            raise ProviderUnavailableError(
                "Live ESI ingestion returned no market summaries for the configured regions and item types."
            )

        names = self.client.get_names(
            [
                *[int(entry["location_id"]) for entry in station_state.values()],
                *[int(entry["system_id"]) for entry in station_state.values()],
            ]
        )
        stations = [
            self._build_station_payload(station_entry, names)
            for station_entry in station_state.values()
            if station_entry["summaries"]
        ]

        notes = (
            f"ESI market batch generated for {len(region_payloads)} region(s), "
            f"{len(selected_item_type_ids[: self.settings.esi_batch_size])} item type(s), "
            f"mode={self.settings.esi_ingestion_mode}, partial_failures={len(partial_failures)}"
        )
        if partial_failures:
            notes = f"{notes}; {partial_failures[0]}"

        return MockMarketBatch(
            source="esi",
            snapshot_at=datetime.now(UTC),
            notes=notes,
            region=region_payloads[0],
            stations=stations,
        )

    def _resolve_regions(self) -> list[MockRegionBatch]:
        configured_region_ids = self.settings.parsed_esi_region_ids()
        configured_region_names = {name.lower(): name for name in self.settings.parsed_esi_region_names()}

        if not configured_region_ids and not configured_region_names:
            raise ProviderConfigurationError(
                "ESI live ingestion requires ESI_REGION_IDS or ESI_REGION_NAMES."
            )

        resolved_ids = list(configured_region_ids)
        if configured_region_names:
            for region_id in self.client.list_region_ids():
                region_payload = self.client.get_region(region_id)
                region_name = str(region_payload["name"])
                if region_name.lower() in configured_region_names and region_id not in resolved_ids:
                    resolved_ids.append(region_id)

        if not resolved_ids:
            raise ProviderConfigurationError("Configured ESI region names could not be resolved.")

        return [
            MockRegionBatch(eve_region_id=region_id, name=str(self.client.get_region(region_id)["name"]))
            for region_id in resolved_ids
        ]

    def _resolve_item_type_ids(self, item_type_ids: list[int] | None) -> list[int]:
        configured_type_ids = item_type_ids or self.settings.parsed_esi_item_type_ids()
        if not configured_type_ids:
            raise ProviderConfigurationError(
                "ESI live ingestion requires ESI_ITEM_TYPE_IDS or active item types in the database."
            )
        return configured_type_ids

    def _get_type_context(self, type_id: int) -> dict[str, object]:
        type_payload = self.client.get_type(type_id)
        group_payload = self.client.get_group(int(type_payload.get("group_id", 0)))
        category_payload = self.client.get_category(int(group_payload.get("category_id", 0)))
        volume = Decimal(str(type_payload.get("packaged_volume") or type_payload.get("volume") or "0.01"))
        return {
            "eve_type_id": type_id,
            "item_name": str(type_payload.get("name", f"Type {type_id}")),
            "group_name": str(group_payload.get("name", "Unknown Group")),
            "category_name": str(category_payload.get("name", "Unknown Category")),
            "volume_m3": volume,
            "packaged_volume_m3": volume,
        }

    def _daily_volume_estimate(
        self,
        history_rows: list[dict[str, object]],
        orders: list[dict[str, object]],
    ) -> Decimal:
        if history_rows:
            trailing_rows = history_rows[-7:]
            total_volume = sum(Decimal(str(row.get("volume", 0))) for row in trailing_rows)
            if trailing_rows:
                return (total_volume / Decimal(len(trailing_rows))).quantize(Decimal("0.01"))

        total_remaining = sum(Decimal(str(order.get("volume_remain", 0))) for order in orders)
        fallback = total_remaining / Decimal("3") if total_remaining > 0 else Decimal("0")
        return fallback.quantize(Decimal("0.01"))

    def _accumulate_order(
        self,
        station_state: dict[tuple[int, int], dict[str, object]],
        region_payload: MockRegionBatch,
        order: dict[str, object],
        type_context: dict[str, object],
        daily_volume_estimate: Decimal,
    ) -> None:
        location_id = int(order["location_id"])
        station_key = (region_payload.eve_region_id, location_id)
        station_entry = station_state.setdefault(
            station_key,
            {
                "location_id": location_id,
                "system_id": int(order.get("system_id", 0)),
                "region": region_payload,
                "summaries": {},
            },
        )
        summaries = station_entry["summaries"]
        summary = summaries.setdefault(
            int(type_context["eve_type_id"]),
            {
                **type_context,
                "buy_price_max": None,
                "sell_price_min": None,
                "buy_volume": 0,
                "sell_volume": 0,
                "daily_volume_estimate": daily_volume_estimate,
            },
        )
        price = Decimal(str(order["price"]))
        volume = int(order.get("volume_remain", 0))

        if bool(order.get("is_buy_order", False)):
            summary["buy_price_max"] = max(summary["buy_price_max"] or price, price)
            summary["buy_volume"] += volume
        else:
            summary["sell_price_min"] = (
                min(summary["sell_price_min"], price)
                if summary["sell_price_min"] is not None
                else price
            )
            summary["sell_volume"] += volume

    def _build_station_payload(
        self,
        station_entry: dict[str, object],
        names: dict[int, dict[str, object]],
    ) -> MockMarketStation:
        location_id = int(station_entry["location_id"])
        system_id = int(station_entry["system_id"])
        location_name = names.get(location_id, {"name": f"Location {location_id}", "category": "station"})
        system_name = names.get(system_id, {"name": f"System {system_id}"})
        summaries = []
        for summary in station_entry["summaries"].values():
            if summary["buy_price_max"] is None and summary["sell_price_min"] is None:
                continue
            if summary["buy_price_max"] is None:
                summary["buy_price_max"] = summary["sell_price_min"]
            if summary["sell_price_min"] is None:
                summary["sell_price_min"] = summary["buy_price_max"]
            summaries.append(
                MockMarketOrderSummary(
                    eve_type_id=int(summary["eve_type_id"]),
                    item_name=str(summary["item_name"]),
                    group_name=str(summary["group_name"]),
                    category_name=str(summary["category_name"]),
                    volume_m3=Decimal(str(summary["volume_m3"])),
                    packaged_volume_m3=Decimal(str(summary["packaged_volume_m3"])),
                    buy_price_max=Decimal(str(summary["buy_price_max"])),
                    sell_price_min=Decimal(str(summary["sell_price_min"])),
                    buy_volume=int(summary["buy_volume"]),
                    sell_volume=int(summary["sell_volume"]),
                    daily_volume_estimate=Decimal(str(summary["daily_volume_estimate"])),
                )
            )

        return MockMarketStation(
            eve_location_id=location_id,
            name=str(location_name.get("name", f"Location {location_id}")),
            system_name=str(system_name.get("name", f"System {system_id}")),
            station_type=str(location_name.get("category", "station")),
            is_trade_hub=len(summaries) >= 2,
            region=station_entry["region"],
            order_summaries=summaries,
        )