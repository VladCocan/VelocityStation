from __future__ import annotations

import platform

from redis import Redis
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url

from app.config.settings import Settings, get_settings
from app.db.session import engine


class SystemRepository:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _database_url(self) -> URL:
        return make_url(self.settings.database_url)

    def get_database_target(self) -> dict[str, str | int | None]:
        database_url = self._database_url()
        return {
            "scheme": database_url.drivername,
            "host": database_url.host,
            "port": database_url.port,
            "database": database_url.database,
        }

    def get_redis_target(self) -> dict[str, str | int | None]:
        redis_client = Redis.from_url(self.settings.redis_url)
        connection_kwargs = redis_client.connection_pool.connection_kwargs
        return {
            "scheme": str(connection_kwargs.get("protocol", "redis")),
            "host": connection_kwargs.get("host"),
            "port": connection_kwargs.get("port"),
            "database": connection_kwargs.get("db"),
        }

    def get_runtime_snapshot(self) -> dict[str, str | int | None]:
        return {
            "python_version": platform.python_version(),
            "environment": self.settings.app_env,
            "api_prefix": self.settings.api_v1_prefix,
        }

    def check_database(self) -> bool:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True

    def check_redis(self) -> bool:
        redis_client = Redis.from_url(self.settings.redis_url, socket_connect_timeout=2)
        return bool(redis_client.ping())
