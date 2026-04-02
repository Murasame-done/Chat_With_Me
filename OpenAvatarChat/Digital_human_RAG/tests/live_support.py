from __future__ import annotations

import copy
from pathlib import Path

from langsmith import Client as LangSmithClient
from pymilvus import MilvusClient
from redis import Redis

from backend.app.config import Settings, get_settings


def make_live_settings(runtime_root: Path, *, suffix: str) -> Settings:
    base = get_settings()
    settings = copy.deepcopy(base)
    settings.env = "test-live"
    settings.schema_version = "2.0"
    settings.deepseek_mock_only = False
    settings.deepseek_fail_fast = True
    settings.redis_enabled = True
    settings.redis_required = True
    settings.milvus_enabled = True
    settings.pageindex_enabled = True
    settings.pageindex_selector_mode = "deepseek"
    settings.langsmith_tracing = True
    settings.redis_key_prefix = f"dh_live_{suffix}"
    settings.langsmith_project = f"{settings.langsmith_project}-live-{suffix}"
    settings.milvus_section_collection = f"dh_sections_live_{suffix}"
    settings.milvus_chunk_collection = f"dh_chunks_live_{suffix}"
    settings.milvus_memory_collection = f"dh_memory_live_{suffix}"
    settings.pageindex_cache_dir = runtime_root / "pageindex_cache"
    settings.data_dir = runtime_root / "data"
    settings.knowledge_dir = runtime_root / "knowledge"
    settings.pageindex_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.knowledge_dir.mkdir(parents=True, exist_ok=True)
    return settings


def milvus_client_for_settings(settings: Settings) -> MilvusClient:
    kwargs = {
        "uri": f"{'https' if settings.milvus_secure else 'http'}://{settings.milvus_host}:{settings.milvus_port}",
        "db_name": settings.milvus_database,
        "timeout": 10,
    }
    if settings.milvus_token:
        kwargs["token"] = settings.milvus_token
    else:
        kwargs["user"] = settings.milvus_user or ""
        kwargs["password"] = settings.milvus_password or ""
    return MilvusClient(**kwargs)


def purge_redis(settings: Settings) -> None:
    client = Redis.from_url(settings.redis_url, decode_responses=True)
    keys = list(client.scan_iter(match=f"{settings.redis_key_prefix}:*"))
    if keys:
        client.delete(*keys)
    client.close()


def drop_collections(settings: Settings) -> None:
    client = milvus_client_for_settings(settings)
    existing = set(client.list_collections())
    for name in (
        settings.milvus_section_collection,
        settings.milvus_chunk_collection,
        settings.milvus_memory_collection,
    ):
        if name in existing:
            client.drop_collection(name)


def ensure_langsmith_project(settings: Settings) -> None:
    if not settings.langsmith_api_key:
        return
    LangSmithClient(api_url=settings.langsmith_endpoint, api_key=settings.langsmith_api_key).create_project(
        settings.langsmith_project,
        upsert=True,
        description="Codex live integration tests for Digital Human backend.",
    )
