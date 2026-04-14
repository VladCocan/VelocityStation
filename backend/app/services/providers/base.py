from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.market import IngestMarketRequest
from app.schemas.provider import MockMarketBatch


class MarketDataProvider(ABC):
    provider_name: str

    @abstractmethod
    def fetch_market_batch(
        self,
        request: IngestMarketRequest,
        item_type_ids: list[int] | None = None,
    ) -> MockMarketBatch:
        raise NotImplementedError
