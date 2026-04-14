from __future__ import annotations

from app.config.settings import Settings
from app.schemas.market import ProviderName
from app.services.providers.base import MarketDataProvider
from app.services.providers.esi_market_provider import EsiMarketProvider
from app.services.providers.exceptions import ProviderConfigurationError
from app.services.providers.mock_market_provider import MockMarketProvider


def build_market_data_provider(provider_name: ProviderName, settings: Settings) -> MarketDataProvider:
    if provider_name == "mock":
        return MockMarketProvider()

    if provider_name == "esi":
        return EsiMarketProvider(settings)

    raise ProviderConfigurationError(f"Unsupported provider: {provider_name}")