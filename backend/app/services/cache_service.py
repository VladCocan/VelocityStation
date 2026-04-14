from __future__ import annotations

import json
from hashlib import sha256
from typing import Any

from redis import Redis
from redis.exceptions import RedisError

from app.config.settings import Settings, get_settings
from app.core.logging import get_logger


class CacheService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.logger = get_logger(__name__)
        self._client = Redis.from_url(
            self.settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )

    def build_key(self, prefix: str, payload: dict[str, Any]) -> str:
        encoded_payload = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        digest = sha256(encoded_payload.encode("utf-8")).hexdigest()
        return f"vs:{prefix}:{digest}"

    def get_json(self, key: str) -> Any | None:
        try:
            raw_value = self._client.get(key)
        except RedisError:
            self.logger.warning("cache.get.failed", extra={"path": key, "status_code": 503})
            return None

        if raw_value is None:
            return None

        try:
            return json.loads(raw_value)
        except json.JSONDecodeError:
            self.delete_key(key)
            return None

    def set_json(
        self, key: str, payload: Any, ttl_seconds: int, registry_key: str | None = None
    ) -> None:
        try:
            self._client.setex(key, ttl_seconds, json.dumps(payload, default=str))
            if registry_key is not None:
                self._client.sadd(registry_key, key)
        except RedisError:
            self.logger.warning("cache.set.failed", extra={"path": key, "status_code": 503})

    def delete_key(self, key: str) -> None:
        try:
            self._client.delete(key)
        except RedisError:
            self.logger.warning("cache.delete.failed", extra={"path": key, "status_code": 503})

    def invalidate_registered(self, registry_key: str) -> None:
        try:
            keys = self._client.smembers(registry_key)
            if keys:
                self._client.delete(*keys)
            self._client.delete(registry_key)
        except RedisError:
            self.logger.warning(
                "cache.invalidate.failed", extra={"path": registry_key, "status_code": 503}
            )
