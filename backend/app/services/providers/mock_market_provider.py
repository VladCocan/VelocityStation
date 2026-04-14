from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from random import Random

from app.schemas.market import IngestMarketRequest
from app.schemas.provider import (
    MockMarketBatch,
    MockMarketOrderSummary,
    MockMarketStation,
    MockRegionBatch,
)
from app.services.providers.base import MarketDataProvider


class MockMarketProvider(MarketDataProvider):
    def fetch_market_batch(
        self,
        request: IngestMarketRequest,
        item_type_ids: list[int] | None = None,
    ) -> MockMarketBatch:
        randomizer = Random(request.seed)

        region = MockRegionBatch(eve_region_id=10000002, name="The Forge")
        stations = [
            self._station_payload(
                randomizer=randomizer,
                eve_location_id=60003760,
                name="Jita IV - Moon 4 - Caldari Navy Assembly Plant",
                system_name="Jita",
                station_type="station",
                is_trade_hub=True,
                station_offset=0,
                buy_bias=Decimal("0.986"),
                sell_bias=Decimal("0.948"),
            ),
            self._station_payload(
                randomizer=randomizer,
                eve_location_id=60008494,
                name="Perimeter - Tranquility Trading Tower",
                system_name="Perimeter",
                station_type="structure",
                is_trade_hub=True,
                station_offset=1,
                buy_bias=Decimal("1.082"),
                sell_bias=Decimal("1.018"),
            ),
            self._station_payload(
                randomizer=randomizer,
                eve_location_id=60004588,
                name="Sobaseki V - Moon 7 - Caldari Navy Logistic Support",
                system_name="Sobaseki",
                station_type="station",
                is_trade_hub=False,
                station_offset=2,
                buy_bias=Decimal("1.028"),
                sell_bias=Decimal("0.988"),
            ),
        ]

        return MockMarketBatch(
            source="mock",
            snapshot_at=datetime.now(UTC),
            notes=f"Mock market batch generated with seed={request.seed}",
            region=region,
            stations=stations,
        )

    def _station_payload(
        self,
        *,
        randomizer: Random,
        eve_location_id: int,
        name: str,
        system_name: str,
        station_type: str,
        is_trade_hub: bool,
        station_offset: int,
        buy_bias: Decimal,
        sell_bias: Decimal,
    ) -> MockMarketStation:
        base_shift = Decimal(str(station_offset))
        items = [
            self._summary(
                randomizer=randomizer,
                eve_type_id=44992,
                item_name="PLEX",
                group_name="Pilot Services",
                category_name="Trade Goods",
                base_buy=Decimal("5580000") + (base_shift * Decimal("9000")),
                base_sell=Decimal("5655000") + (base_shift * Decimal("11000")),
                volume_m3=Decimal("0.01"),
                packaged_volume_m3=Decimal("0.01"),
                base_volume=2200,
                buy_bias=buy_bias,
                sell_bias=sell_bias,
            ),
            self._summary(
                randomizer=randomizer,
                eve_type_id=34,
                item_name="Tritanium",
                group_name="Standard Mineral",
                category_name="Material",
                base_buy=Decimal("4.11") + (base_shift * Decimal("0.03")),
                base_sell=Decimal("4.26") + (base_shift * Decimal("0.04")),
                volume_m3=Decimal("0.01"),
                packaged_volume_m3=Decimal("0.01"),
                base_volume=1_400_000,
                buy_bias=buy_bias,
                sell_bias=sell_bias,
            ),
            self._summary(
                randomizer=randomizer,
                eve_type_id=28999,
                item_name="Warp Disruptor II",
                group_name="Electronic Warfare",
                category_name="Module",
                base_buy=Decimal("1310000") + (base_shift * Decimal("8000")),
                base_sell=Decimal("1418000") + (base_shift * Decimal("12000")),
                volume_m3=Decimal("5.00"),
                packaged_volume_m3=Decimal("5.00"),
                base_volume=480,
                buy_bias=buy_bias,
                sell_bias=sell_bias,
            ),
            self._summary(
                randomizer=randomizer,
                eve_type_id=12005,
                item_name="Ogre II",
                group_name="Combat Drone",
                category_name="Drone",
                base_buy=Decimal("1830000") + (base_shift * Decimal("9000")),
                base_sell=Decimal("1965000") + (base_shift * Decimal("12000")),
                volume_m3=Decimal("25.00"),
                packaged_volume_m3=Decimal("25.00"),
                base_volume=260,
                buy_bias=buy_bias,
                sell_bias=sell_bias,
            ),
        ]

        return MockMarketStation(
            eve_location_id=eve_location_id,
            name=name,
            system_name=system_name,
            station_type=station_type,
            is_trade_hub=is_trade_hub,
            order_summaries=items,
        )

    def _summary(
        self,
        *,
        randomizer: Random,
        eve_type_id: int,
        item_name: str,
        group_name: str,
        category_name: str,
        base_buy: Decimal,
        base_sell: Decimal,
        volume_m3: Decimal,
        packaged_volume_m3: Decimal,
        base_volume: int,
        buy_bias: Decimal,
        sell_bias: Decimal,
    ) -> MockMarketOrderSummary:
        buy_adjustment = Decimal(str(randomizer.uniform(-0.02, 0.02)))
        sell_adjustment = Decimal(str(randomizer.uniform(0.01, 0.045)))
        buy_price = (base_buy * buy_bias * (Decimal("1") + buy_adjustment)).quantize(
            Decimal("0.01")
        )
        sell_price = (base_sell * sell_bias * (Decimal("1") + sell_adjustment)).quantize(
            Decimal("0.01")
        )

        if sell_price <= buy_price:
            sell_price = (buy_price * Decimal("1.01")).quantize(Decimal("0.01"))

        return MockMarketOrderSummary(
            eve_type_id=eve_type_id,
            item_name=item_name,
            group_name=group_name,
            category_name=category_name,
            volume_m3=volume_m3,
            packaged_volume_m3=packaged_volume_m3,
            buy_price_max=buy_price,
            sell_price_min=sell_price,
            buy_volume=max(base_volume + randomizer.randint(-300, 5000), 1),
            sell_volume=max(base_volume + randomizer.randint(-250, 4500), 1),
        )
