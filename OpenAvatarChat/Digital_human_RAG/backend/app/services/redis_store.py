"""Redis-backed JSON state store."""

from __future__ import annotations

import json
from typing import Any

from redis import Redis
from redis.exceptions import RedisError

from backend.app.config import Settings
from backend.app.services.exceptions import RedisServiceError


class RedisStateStore:
    def __init__(self, settings: Settings, client: Redis | None = None) -> None:
        self.settings = settings
        self.client = client or Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_timeout=settings.redis_socket_timeout_s,
            socket_connect_timeout=settings.redis_socket_timeout_s,
        )

    def prefixed(self, suffix: str) -> str:
        return f"{self.settings.redis_key_prefix}:{suffix}"

    def ping(self) -> bool:
        try:
            return bool(self.client.ping())
        except RedisError as exc:  # pragma: no cover - depends on runtime stack
            raise RedisServiceError(
                code="REDIS_UNAVAILABLE",
                message="Redis is unavailable.",
                status_code=503,
                details={"reason": str(exc)},
            ) from exc

    def get_json(self, suffix: str, *, default: Any = None) -> Any:
        try:
            raw = self.client.get(self.prefixed(suffix))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_READ_FAILED",
                message="Failed to read from Redis.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc
        if raw is None:
            return default
        return json.loads(raw)

    def set_json(self, suffix: str, value: Any) -> None:
        try:
            self.client.set(self.prefixed(suffix), json.dumps(value, ensure_ascii=False))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_WRITE_FAILED",
                message="Failed to write to Redis.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc

    def delete(self, suffix: str) -> None:
        try:
            self.client.delete(self.prefixed(suffix))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_WRITE_FAILED",
                message="Failed to delete Redis key.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc

    def lpush_json(self, suffix: str, value: Any) -> None:
        try:
            self.client.lpush(self.prefixed(suffix), json.dumps(value, ensure_ascii=False))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_WRITE_FAILED",
                message="Failed to push Redis list item.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc

    def lrange_json(self, suffix: str, start: int, end: int) -> list[Any]:
        try:
            raw_items = self.client.lrange(self.prefixed(suffix), start, end)
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_READ_FAILED",
                message="Failed to read Redis list items.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc
        return [json.loads(item) for item in raw_items]

    def hset_json(self, suffix: str, field_name: str, value: Any) -> None:
        try:
            self.client.hset(self.prefixed(suffix), field_name, json.dumps(value, ensure_ascii=False))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_WRITE_FAILED",
                message="Failed to write Redis hash field.",
                status_code=503,
                details={"key": suffix, "field": field_name, "reason": str(exc)},
            ) from exc

    def hget_json(self, suffix: str, field_name: str, *, default: Any = None) -> Any:
        try:
            raw = self.client.hget(self.prefixed(suffix), field_name)
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_READ_FAILED",
                message="Failed to read Redis hash field.",
                status_code=503,
                details={"key": suffix, "field": field_name, "reason": str(exc)},
            ) from exc
        if raw is None:
            return default
        return json.loads(raw)

    def hgetall_json(self, suffix: str) -> dict[str, Any]:
        try:
            raw = self.client.hgetall(self.prefixed(suffix))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_READ_FAILED",
                message="Failed to read Redis hash.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc
        return {key: json.loads(value) for key, value in raw.items()}

    def xadd_json(self, suffix: str, value: Any) -> str:
        try:
            return str(self.client.xadd(self.prefixed(suffix), {"payload": json.dumps(value, ensure_ascii=False)}))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_WRITE_FAILED",
                message="Failed to append Redis stream item.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc

    def xrange_json(self, suffix: str) -> list[dict[str, Any]]:
        try:
            rows = self.client.xrange(self.prefixed(suffix))
        except RedisError as exc:
            raise RedisServiceError(
                code="REDIS_READ_FAILED",
                message="Failed to read Redis stream.",
                status_code=503,
                details={"key": suffix, "reason": str(exc)},
            ) from exc
        parsed: list[dict[str, Any]] = []
        for message_id, payload in rows:
            parsed.append({"id": message_id, **json.loads(payload["payload"])})
        return parsed
