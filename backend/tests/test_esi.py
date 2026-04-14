from __future__ import annotations

import httpx

from app.config.settings import Settings
from app.schemas.market import IngestMarketRequest
from app.services.providers.esi_client import EsiClient
from app.services.providers.esi_market_provider import EsiMarketProvider
from app.services.providers.factory import build_market_data_provider
from app.services.providers.mock_market_provider import MockMarketProvider


def test_provider_factory_supports_mock_and_esi() -> None:
    settings = Settings(esi_region_ids="10000002", esi_item_type_ids="34")

    assert isinstance(build_market_data_provider("mock", settings), MockMarketProvider)
    assert isinstance(build_market_data_provider("esi", settings), EsiMarketProvider)


def test_esi_client_retries_and_paginates() -> None:
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url)))
        if len(calls) == 1:
            return httpx.Response(status_code=503, request=request)

        page = request.url.params.get("page", "1")
        return httpx.Response(
            status_code=200,
            headers={"X-Pages": "2"},
            json=[
                {
                    "order_id": int(page),
                    "location_id": 60003760,
                    "system_id": 30000142,
                    "is_buy_order": False,
                    "price": 10,
                    "volume_remain": 5,
                }
            ],
            request=request,
        )

    client = EsiClient(
        Settings(
            esi_max_retries=1,
            esi_retry_backoff_seconds=0,
            esi_region_ids="10000002",
            esi_item_type_ids="34",
        ),
        transport=httpx.MockTransport(handler),
    )
    results = client.get_market_orders(region_id=10000002, type_id=34, max_pages=5)

    assert len(results) == 2
    assert len(calls) == 3


def test_esi_market_provider_builds_station_summaries_from_mocked_esi() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/universe/regions/":
            return httpx.Response(status_code=200, json=[10000002], request=request)
        if request.url.path == "/universe/regions/10000002/":
            return httpx.Response(
                status_code=200,
                json={"region_id": 10000002, "name": "The Forge"},
                request=request,
            )
        if request.url.path == "/universe/types/34/":
            return httpx.Response(
                status_code=200,
                json={"type_id": 34, "name": "Tritanium", "group_id": 18, "volume": 0.01},
                request=request,
            )
        if request.url.path == "/universe/groups/18/":
            return httpx.Response(
                status_code=200,
                json={"group_id": 18, "name": "Standard Mineral", "category_id": 4},
                request=request,
            )
        if request.url.path == "/universe/categories/4/":
            return httpx.Response(
                status_code=200,
                json={"category_id": 4, "name": "Material"},
                request=request,
            )
        if request.url.path == "/markets/10000002/orders/":
            return httpx.Response(
                status_code=200,
                headers={"X-Pages": "1"},
                json=[
                    {
                        "location_id": 60003760,
                        "system_id": 30000142,
                        "is_buy_order": True,
                        "price": 4.20,
                        "volume_remain": 1000,
                    },
                    {
                        "location_id": 60008494,
                        "system_id": 30000144,
                        "is_buy_order": False,
                        "price": 4.35,
                        "volume_remain": 1200,
                    },
                ],
                request=request,
            )
        if request.url.path == "/markets/10000002/history/":
            return httpx.Response(
                status_code=200,
                json=[{"date": "2026-04-13", "volume": 9000}],
                request=request,
            )
        if request.url.path == "/universe/names/":
            return httpx.Response(
                status_code=200,
                json=[
                    {
                        "id": 60003760,
                        "name": "Jita IV - Moon 4 - Caldari Navy Assembly Plant",
                        "category": "station",
                    },
                    {
                        "id": 60008494,
                        "name": "Perimeter - Tranquility Trading Tower",
                        "category": "structure",
                    },
                    {"id": 30000142, "name": "Jita", "category": "solar_system"},
                    {"id": 30000144, "name": "Perimeter", "category": "solar_system"},
                ],
                request=request,
            )
        if request.url.path == "/status/":
            return httpx.Response(status_code=200, json={"players": 12345}, request=request)
        raise AssertionError(f"Unhandled path: {request.url.path}")

    settings = Settings(
        esi_region_ids="10000002",
        esi_item_type_ids="34",
        esi_retry_backoff_seconds=0,
        esi_max_retries=0,
        esi_ingestion_mode="orders+history",
    )
    client = EsiClient(settings, transport=httpx.MockTransport(handler))
    provider = EsiMarketProvider(settings, client=client)

    batch = provider.fetch_market_batch(IngestMarketRequest(provider="esi"), item_type_ids=[34])

    assert batch.source == "esi"
    assert batch.region.name == "The Forge"
    assert len(batch.stations) == 2
    first_summary = batch.stations[0].order_summaries[0]
    assert first_summary.eve_type_id == 34
    assert first_summary.daily_volume_estimate is not None
    assert first_summary.group_name == "Standard Mineral"