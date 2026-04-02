"""Domain-specific exceptions and error helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AppServiceError(Exception):
    code: str
    message: str
    status_code: int = 500
    details: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        if not self.details:
            return f"{self.code}: {self.message}"
        return f"{self.code}: {self.message} | details={self.details}"

    def to_payload(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class RedisServiceError(AppServiceError):
    pass


class MilvusServiceError(AppServiceError):
    pass


class DeepSeekServiceError(AppServiceError):
    pass


class ImportServiceError(AppServiceError):
    pass


class SchemaValidationError(AppServiceError):
    pass
