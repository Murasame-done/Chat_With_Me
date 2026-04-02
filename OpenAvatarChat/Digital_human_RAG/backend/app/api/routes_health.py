"""Health routes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.schemas.api import HealthPayload, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthResponse)
def health_live(request: Request) -> HealthResponse:
    container = request.app.state.container
    payload = HealthPayload(
        name=container.settings.app_name,
        env=container.settings.env,
        status="alive",
        services={},
    )
    return HealthResponse(
        schema_version=container.settings.schema_version,
        payload=payload,
    )


@router.get("/health/ready", response_model=HealthResponse)
def health_ready(request: Request) -> HealthResponse:
    container = request.app.state.container
    snapshot = container.health_registry.snapshot()
    payload = HealthPayload(
        name=container.settings.app_name,
        env=container.settings.env,
        status=container.health_registry.overall_status(),
        services=snapshot,
    )
    return HealthResponse(
        schema_version=container.settings.schema_version,
        payload=payload,
    )


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    return health_ready(request)
