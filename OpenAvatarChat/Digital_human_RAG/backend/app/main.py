"""FastAPI entrypoint."""

from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.router import api_router
from backend.app.dependencies import AppContainer, build_container
from backend.app.schemas.api import ErrorPayload, ErrorResponse
from backend.app.services.exceptions import AppServiceError


def create_app(container: AppContainer | None = None) -> FastAPI:
    container = container or build_container()
    app = FastAPI(title=container.settings.app_name, version=container.settings.schema_version)
    app.state.container = container

    @app.exception_handler(AppServiceError)
    async def handle_app_service_error(request: Request, exc: AppServiceError) -> JSONResponse:
        response = ErrorResponse(
            schema_version=container.settings.schema_version,
            meta={
                "request_id": request.headers.get("x-request-id") or str(uuid4()),
                "source": "api",
                "status": "error",
            },
            payload=ErrorPayload(code=exc.code, message=exc.message, details=exc.details),
        )
        return JSONResponse(status_code=exc.status_code, content=response.model_dump())

    app.include_router(api_router, prefix=container.settings.api_prefix)
    return app


app = create_app()
