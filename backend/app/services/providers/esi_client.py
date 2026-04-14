from __future__ import annotations

from collections.abc import Iterable
from time import sleep
from typing import Any

import httpx

from app.config.settings import Settings
from app.core.logging import get_logger
from app.services.providers.exceptions import ProviderHttpError, ProviderUnavailableError


class EsiClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self.settings = settings
        self.logger = get_logger(__name__)
        self.client = httpx.Client(
            base_url=settings.esi_base_url.rstrip("/"),
            headers={"User-Agent": settings.esi_user_agent},
            timeout=settings.esi_timeout_seconds,
            transport=transport,
        )
        self._type_cache: dict[int, dict[str, Any]] = {}
        self._group_cache: dict[int, dict[str, Any]] = {}
        self._category_cache: dict[int, dict[str, Any]] = {}
        self._region_cache: dict[int, dict[str, Any]] = {}

    def check_connectivity(self) -> dict[str, Any]:
        try:
            response = self._request("GET", "/status/")
            return {
                "connectivity_ok": True,
                "status_code": response.status_code,
                "status_message": "Connected to ESI status endpoint.",
            }
        except (ProviderHttpError, ProviderUnavailableError) as exc:
            return {
                "connectivity_ok": False,
                "status_code": None,
                "status_message": str(exc),
            }

    def list_region_ids(self) -> list[int]:
        payload = self._request_json("GET", "/universe/regions/")
        return [int(region_id) for region_id in payload]

    def get_region(self, region_id: int) -> dict[str, Any]:
        if region_id not in self._region_cache:
            self._region_cache[region_id] = self._request_json("GET", f"/universe/regions/{region_id}/")
        return self._region_cache[region_id]

    def get_type(self, type_id: int) -> dict[str, Any]:
        if type_id not in self._type_cache:
            self._type_cache[type_id] = self._request_json("GET", f"/universe/types/{type_id}/")
        return self._type_cache[type_id]

    def get_group(self, group_id: int) -> dict[str, Any]:
        if group_id not in self._group_cache:
            self._group_cache[group_id] = self._request_json("GET", f"/universe/groups/{group_id}/")
        return self._group_cache[group_id]

    def get_category(self, category_id: int) -> dict[str, Any]:
        if category_id not in self._category_cache:
            self._category_cache[category_id] = self._request_json(
                "GET", f"/universe/categories/{category_id}/"
            )
        return self._category_cache[category_id]

    def get_market_orders(self, region_id: int, type_id: int, max_pages: int) -> list[dict[str, Any]]:
        path = f"/markets/{region_id}/orders/"
        first_response = self._request(
            "GET",
            path,
            params={"order_type": "all", "type_id": type_id, "page": 1},
        )
        orders = list(first_response.json())
        total_pages = min(int(first_response.headers.get("X-Pages", "1")), max_pages)

        for page in range(2, total_pages + 1):
            response = self._request(
                "GET",
                path,
                params={"order_type": "all", "type_id": type_id, "page": page},
            )
            orders.extend(list(response.json()))

        return orders

    def get_market_history(self, region_id: int, type_id: int) -> list[dict[str, Any]]:
        return list(
            self._request_json("GET", f"/markets/{region_id}/history/", params={"type_id": type_id})
        )

    def get_names(self, ids: Iterable[int]) -> dict[int, dict[str, Any]]:
        unique_ids = sorted(set(int(value) for value in ids))
        if not unique_ids:
            return {}

        try:
            response = self._request("POST", "/universe/names/", json=unique_ids)
            return {int(entry["id"]): entry for entry in response.json()}
        except ProviderHttpError:
            resolved_names: dict[int, dict[str, Any]] = {}
            for entity_id in unique_ids:
                try:
                    response = self._request("POST", "/universe/names/", json=[entity_id])
                except ProviderHttpError:
                    continue
                for entry in response.json():
                    resolved_names[int(entry["id"])] = entry
            return resolved_names

    def _request_json(self, method: str, path: str, **kwargs: Any) -> Any:
        return self._request(method, path, **kwargs).json()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        for attempt in range(1, self.settings.esi_max_retries + 2):
            try:
                response = self.client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                self.logger.warning(
                    "esi.request.transport_error",
                    extra={"path": path, "method": method, "status_code": 503},
                )
                if attempt <= self.settings.esi_max_retries:
                    sleep(self.settings.esi_retry_backoff_seconds * attempt)
                    continue
                raise ProviderUnavailableError(f"ESI request failed for {path}: {exc}") from exc

            if response.status_code < 400:
                return response

            if response.status_code in {420, 500, 502, 503, 504} and attempt <= self.settings.esi_max_retries:
                self.logger.warning(
                    "esi.request.retrying",
                    extra={"path": path, "method": method, "status_code": response.status_code},
                )
                sleep(self.settings.esi_retry_backoff_seconds * attempt)
                continue

            raise ProviderHttpError(f"ESI request failed for {path} with status {response.status_code}")

        raise ProviderUnavailableError(f"ESI request failed for {path}")