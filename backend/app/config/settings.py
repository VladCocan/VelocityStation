from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VelocityStation Backend"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_version: str = "0.2.0"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    app_secret_key: str = "velocitystation-dev-secret-key"
    data_encryption_key: str = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
    frontend_base_url: str = "http://localhost:13000"
    cors_allowed_origins: str = "http://localhost:13000,http://127.0.0.1:13000"
    database_echo: bool = False
    database_url: str = "postgresql+psycopg://eve_trader:eve_trader@db:5432/eve_trader"
    redis_url: str = "redis://redis:6379/0"
    market_data_provider: Literal["mock", "esi"] = "mock"
    esi_base_url: str = "https://esi.evetech.net/latest"
    esi_user_agent: str = "VelocityStation/0.2.0"
    esi_timeout_seconds: float = 10.0
    esi_max_retries: int = 3
    esi_retry_backoff_seconds: float = 1.5
    esi_region_ids: str = "10000002"
    esi_region_names: str = ""
    esi_item_type_ids: str = ""
    esi_max_pages: int = 3
    esi_batch_size: int = 10
    esi_ingestion_mode: Literal["orders", "orders+history"] = "orders+history"
    cache_regions_ttl_seconds: int = 300
    cache_items_ttl_seconds: int = 300
    cache_opportunities_ttl_seconds: int = 120
    default_scope_type: str = "default"
    auth_session_ttl_hours: int = 720
    auth_password_iterations: int = 600000
    sso_base_url: str = "https://login.eveonline.com/v2/oauth"
    sso_token_url: str = "https://login.eveonline.com/v2/oauth/token"
    sso_authorize_url: str = "https://login.eveonline.com/v2/oauth/authorize"
    sso_jwks_url: str = "https://login.eveonline.com/oauth/jwks"
    sso_client_id: str = ""
    sso_client_secret: str = ""
    sso_redirect_uri: str = "http://localhost:18000/api/v1/eve-sso/callback"
    sso_scopes: str = (
        "esi-wallet.read_character_wallet.v1,"
        "esi-markets.read_character_orders.v1,"
        "esi-assets.read_assets.v1,"
        "publicData"
    )
    character_sync_provider: Literal["mock", "esi"] = "mock"
    character_sync_enabled: bool = True
    character_sync_wallet_enabled: bool = True
    character_sync_orders_enabled: bool = True
    character_sync_assets_enabled: bool = True
    notification_email_from: str = "noreply@velocitystation.local"
    notification_smtp_host: str = ""
    notification_smtp_port: int = 587
    notification_smtp_username: str = ""
    notification_smtp_password: str = ""
    notification_smtp_use_tls: bool = True
    notification_webhook_timeout_seconds: float = 10.0
    notification_retry_limit: int = 3
    notification_retry_backoff_seconds: int = 60
    billing_provider: Literal["mock"] = "mock"
    billing_free_plan_code: str = "free"
    billing_paid_plan_code: str = "pro"
    billing_mock_checkout_base_url: str = "http://localhost:13000/billing/mock-checkout"
    metrics_enabled: bool = True
    worker_provider: Literal["mock", "esi"] = "mock"
    worker_poll_interval_seconds: int = 300
    worker_seed_start: int = 700
    worker_min_profit_per_unit: Decimal = Decimal("10.00")
    worker_broker_fee_percent: Decimal = Decimal("1.25")
    worker_transaction_tax_percent: Decimal = Decimal("3.20")
    worker_hauling_buffer_percent: Decimal = Decimal("0.40")
    worker_alert_evaluation_enabled: bool = True
    worker_character_sync_enabled: bool = True
    worker_analytics_enabled: bool = True
    worker_notifications_enabled: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def parsed_esi_region_ids(self) -> list[int]:
        return _parse_csv_ints(self.esi_region_ids)

    def parsed_esi_region_names(self) -> list[str]:
        return _parse_csv_strings(self.esi_region_names)

    def parsed_esi_item_type_ids(self) -> list[int]:
        return _parse_csv_ints(self.esi_item_type_ids)

    def parsed_cors_allowed_origins(self) -> list[str]:
        return _parse_csv_strings(self.cors_allowed_origins)

    def parsed_sso_scopes(self) -> list[str]:
        return _parse_csv_strings(self.sso_scopes)


def _parse_csv_strings(raw_value: str) -> list[str]:
    return [part.strip() for part in raw_value.split(",") if part.strip()]


def _parse_csv_ints(raw_value: str) -> list[int]:
    values: list[int] = []
    for part in _parse_csv_strings(raw_value):
        values.append(int(part))
    return values


@lru_cache
def get_settings() -> Settings:
    return Settings()
