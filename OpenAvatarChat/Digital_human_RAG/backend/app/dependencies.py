"""Dependency container."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.app.config import Settings, get_settings
from backend.app.graph.builder import build_graph
from backend.app.graph.nodes import GraphDependencies
from backend.app.services.deepseek_client import DeepSeekClient
from backend.app.services.health_registry import HealthRegistry
from backend.app.services.knowledge_registry import KnowledgeRegistry
from backend.app.services.memory_store import MemoryStore
from backend.app.services.milvus_adapter import MilvusAdapter
from backend.app.services.pageindex_adapter import PageIndexAdapter
from backend.app.services.redis_store import RedisStateStore
from backend.app.services.retrieval_orchestrator import RetrievalOrchestrator
from backend.app.services.telemetry import configure_langsmith


@dataclass(slots=True)
class AppContainer:
    settings: Settings
    health_registry: HealthRegistry
    redis_store: RedisStateStore
    knowledge_registry: KnowledgeRegistry
    memory_store: MemoryStore
    milvus: MilvusAdapter
    pageindex: PageIndexAdapter
    retrieval_orchestrator: RetrievalOrchestrator
    deepseek_client: DeepSeekClient
    graph: object


def build_container(
    *,
    settings: Settings | None = None,
    redis_client: Any | None = None,
    deepseek_provider: Any | None = None,
    milvus_backend: Any | None = None,
) -> AppContainer:
    settings = settings or get_settings()
    configure_langsmith(settings)
    health_registry = HealthRegistry()
    health_registry.register("redis", configured=settings.redis_enabled, details={"url": settings.redis_url})
    health_registry.register(
        "deepseek",
        configured=bool(settings.deepseek_api_key or deepseek_provider),
        details={"base_url": settings.deepseek_base_url, "model": settings.deepseek_model},
    )
    health_registry.register(
        "langsmith",
        configured=settings.langsmith_tracing and bool(settings.langsmith_api_key),
        details={"project": settings.langsmith_project, "endpoint": settings.langsmith_endpoint},
    )
    health_registry.register(
        "pageindex",
        configured=settings.pageindex_enabled,
        details={"selector_mode": settings.pageindex_selector_mode},
    )
    health_registry.register(
        "milvus",
        configured=settings.milvus_enabled,
        details={"host": settings.milvus_host, "database": settings.milvus_database},
    )

    redis_store = RedisStateStore(settings, client=redis_client)
    if settings.redis_enabled:
        try:
            redis_store.ping()
            health_registry.mark_success("redis", details={"url": settings.redis_url})
        except Exception as exc:
            health_registry.mark_failure("redis", error_code="UNAVAILABLE", details={"reason": str(exc)}, configured=True)

    knowledge_registry = KnowledgeRegistry(redis_store)
    memory_store = MemoryStore(redis_store)
    deepseek_client = DeepSeekClient(settings, provider=deepseek_provider, health_registry=health_registry)
    pageindex = PageIndexAdapter(
        settings.pageindex_cache_dir,
        redis_store,
        selector_mode=settings.pageindex_selector_mode,
        llm_selector=deepseek_client.select_pageindex_nodes if settings.pageindex_selector_mode != "deterministic" else None,
    )
    milvus = MilvusAdapter(
        settings=settings,
        store=redis_store,
        registry=knowledge_registry,
        health_registry=health_registry,
        backend=milvus_backend,
    )
    retrieval_orchestrator = RetrievalOrchestrator(milvus, pageindex, knowledge_registry)
    graph = build_graph(
        GraphDependencies(
            settings=settings,
            memory_store=memory_store,
            retrieval_orchestrator=retrieval_orchestrator,
            deepseek_client=deepseek_client,
        )
    )

    if settings.langsmith_tracing and settings.langsmith_api_key:
        health_registry.mark_success(
            "langsmith",
            details={"project": settings.langsmith_project, "endpoint": settings.langsmith_endpoint},
        )
    elif settings.langsmith_tracing:
        health_registry.mark_failure("langsmith", error_code="UNCONFIGURED", details={"reason": "LANGSMITH_API_KEY missing"}, configured=True)

    if settings.pageindex_enabled:
        health_registry.mark_success(
            "pageindex",
            details={"cache_dir": str(settings.pageindex_cache_dir), "selector_mode": settings.pageindex_selector_mode},
        )

    return AppContainer(
        settings=settings,
        health_registry=health_registry,
        redis_store=redis_store,
        knowledge_registry=knowledge_registry,
        memory_store=memory_store,
        milvus=milvus,
        pageindex=pageindex,
        retrieval_orchestrator=retrieval_orchestrator,
        deepseek_client=deepseek_client,
        graph=graph,
    )
