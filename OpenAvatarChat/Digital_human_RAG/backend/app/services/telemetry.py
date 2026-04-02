"""LangSmith tracing helpers with safe fallbacks."""

from __future__ import annotations

from contextlib import contextmanager
from functools import wraps
from typing import Any, Callable

from backend.app.config import Settings

try:
    from langsmith import traceable, tracing_context
except Exception:  # pragma: no cover - import is environment dependent
    traceable = None
    tracing_context = None


def configure_langsmith(settings: Settings) -> None:
    import os

    if not settings.langsmith_tracing:
        os.environ["LANGSMITH_TRACING"] = "false"
        return
    if settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    if settings.langsmith_endpoint:
        os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint

    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    os.environ["LANGSMITH_TRACING"] = "true" if settings.langsmith_tracing else "false"


def maybe_traceable(*, name: str, run_type: str = "chain") -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        if traceable is None:
            return func
        traced = traceable(name=name, run_type=run_type)(func)
        return traced

    return decorator


@contextmanager
def tracing_scope(*, enabled: bool, project_name: str, metadata: dict[str, Any] | None = None, tags: list[str] | None = None):
    if not enabled or tracing_context is None:
        yield
        return
    with tracing_context(project_name=project_name, metadata=metadata or {}, tags=tags or []):
        yield


def traced_call(
    func: Callable[..., Any],
    *,
    name: str,
    run_type: str = "chain",
) -> Callable[..., Any]:
    if traceable is None:
        return func
    return traceable(name=name, run_type=run_type)(func)
