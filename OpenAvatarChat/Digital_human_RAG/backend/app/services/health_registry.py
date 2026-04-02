"""Service health state tracking."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class DependencyHealth:
    configured: bool = False
    status: str = "unknown"
    reachable: bool = False
    last_success_at: str | None = None
    error_code: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


class HealthRegistry:
    def __init__(self) -> None:
        self._services: dict[str, DependencyHealth] = {}

    def register(self, name: str, *, configured: bool, details: dict[str, Any] | None = None) -> None:
        self._services[name] = DependencyHealth(
            configured=configured,
            status="configured" if configured else "disabled",
            reachable=False,
            details=details or {},
        )

    def mark_success(self, name: str, *, details: dict[str, Any] | None = None) -> None:
        current = self._services.setdefault(name, DependencyHealth())
        current.status = "ready"
        current.reachable = True
        current.last_success_at = _utc_now()
        current.error_code = None
        if details is not None:
            current.details = details

    def mark_failure(
        self,
        name: str,
        *,
        error_code: str,
        details: dict[str, Any] | None = None,
        configured: bool | None = None,
    ) -> None:
        current = self._services.setdefault(name, DependencyHealth())
        if configured is not None:
            current.configured = configured
        current.status = "failed"
        current.reachable = False
        current.error_code = error_code
        if details is not None:
            current.details = details

    def snapshot(self) -> dict[str, dict[str, Any]]:
        return {
            name: {
                "configured": item.configured,
                "status": item.status,
                "reachable": item.reachable,
                "last_success_at": item.last_success_at,
                "error_code": item.error_code,
                "details": deepcopy(item.details),
            }
            for name, item in self._services.items()
        }

    def overall_status(self) -> str:
        services = self.snapshot().values()
        if not services:
            return "unknown"
        if any(item["configured"] and item["status"] != "ready" for item in services):
            return "degraded"
        return "ready"

