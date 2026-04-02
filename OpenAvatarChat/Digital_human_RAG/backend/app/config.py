"""Application settings and local `.env` loading."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if value and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _as_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value is not None else default


def _as_float(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value is not None else default


def _as_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value) if value else default


def _normalize_host(value: str) -> str:
    return "localhost" if value.strip().lower() == "local" else value


_load_env_file(ENV_FILE)


@dataclass(slots=True)
class Settings:
    project_root: Path = field(default_factory=lambda: PROJECT_ROOT)
    env_file: Path = field(default_factory=lambda: ENV_FILE)
    app_name: str = "Digital Human Backend"
    api_prefix: str = "/api/v1"
    schema_version: str = "2.0"
    env: str = field(default_factory=lambda: os.getenv("APP_ENV", "dev"))

    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    redis_enabled: bool = field(default_factory=lambda: _as_bool("REDIS_ENABLED", True))
    redis_required: bool = field(default_factory=lambda: _as_bool("REDIS_REQUIRED", True))
    redis_key_prefix: str = field(default_factory=lambda: os.getenv("REDIS_KEY_PREFIX", "dh"))
    redis_socket_timeout_s: float = field(default_factory=lambda: _as_float("REDIS_SOCKET_TIMEOUT_S", 5.0))

    deepseek_api_key: str | None = field(default_factory=lambda: os.getenv("DEEPSEEK_API_KEY"))
    deepseek_base_url: str = field(default_factory=lambda: os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))
    deepseek_model: str = field(default_factory=lambda: os.getenv("DEEPSEEK_MODEL", "deepseek-chat"))
    deepseek_timeout_s: float = field(default_factory=lambda: _as_float("DEEPSEEK_TIMEOUT_S", 60.0))
    deepseek_fail_fast: bool = field(default_factory=lambda: _as_bool("DEEPSEEK_FAIL_FAST", True))
    deepseek_mock_only: bool = field(default_factory=lambda: _as_bool("DEEPSEEK_MOCK_ONLY", False))

    langsmith_project: str = field(default_factory=lambda: os.getenv("LANGSMITH_PROJECT", "psych-avatar-dev"))
    langsmith_api_key: str | None = field(default_factory=lambda: os.getenv("LANGSMITH_API_KEY"))
    langsmith_tracing: bool = field(default_factory=lambda: _as_bool("LANGSMITH_TRACING", True))
    langsmith_endpoint: str = field(default_factory=lambda: os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com"))

    risk_threshold: float = field(default_factory=lambda: _as_float("RISK_THRESHOLD", 0.7))

    milvus_enabled: bool = field(default_factory=lambda: _as_bool("MILVUS_ENABLED", True))
    milvus_host: str = field(default_factory=lambda: _normalize_host(os.getenv("MILVUS_HOST", "localhost")))
    milvus_port: int = field(default_factory=lambda: _as_int("MILVUS_PORT", 19530))
    milvus_user: str | None = field(default_factory=lambda: os.getenv("MILVUS_USER") or None)
    milvus_password: str | None = field(default_factory=lambda: os.getenv("MILVUS_PASSWORD") or None)
    milvus_token: str | None = field(default_factory=lambda: os.getenv("MILVUS_TOKEN") or None)
    milvus_secure: bool = field(default_factory=lambda: _as_bool("MILVUS_SECURE", False))
    milvus_database: str = field(default_factory=lambda: os.getenv("MILVUS_DATABASE", "default"))
    milvus_schema_version: str = field(default_factory=lambda: os.getenv("MILVUS_SCHEMA_VERSION", "dh_v1"))
    milvus_section_collection: str = field(default_factory=lambda: os.getenv("MILVUS_SECTION_COLLECTION", "dh_sections"))
    milvus_chunk_collection: str = field(default_factory=lambda: os.getenv("MILVUS_CHUNK_COLLECTION", "dh_chunks"))
    milvus_memory_collection: str = field(default_factory=lambda: os.getenv("MILVUS_MEMORY_COLLECTION", "dh_memory"))
    milvus_dense_top_k: int = field(default_factory=lambda: _as_int("MILVUS_DENSE_TOP_K", 24))
    milvus_sparse_top_k: int = field(default_factory=lambda: _as_int("MILVUS_SPARSE_TOP_K", 24))
    milvus_hybrid_rrf_k: int = field(default_factory=lambda: _as_int("MILVUS_HYBRID_RRF_K", 60))
    milvus_dense_ef: int = field(default_factory=lambda: _as_int("MILVUS_DENSE_EF", 64))
    milvus_dense_hnsw_m: int = field(default_factory=lambda: _as_int("MILVUS_DENSE_HNSW_M", 32))
    milvus_dense_hnsw_ef_construction: int = field(default_factory=lambda: _as_int("MILVUS_DENSE_HNSW_EF_CONSTRUCTION", 200))

    pageindex_enabled: bool = field(default_factory=lambda: _as_bool("PAGEINDEX_ENABLED", True))
    pageindex_selector_mode: str = field(default_factory=lambda: os.getenv("PAGEINDEX_SELECTOR_MODE", "deterministic"))
    pageindex_cache_dir: Path = field(
        default_factory=lambda: _as_path(
            "PAGEINDEX_CACHE_DIR",
            PROJECT_ROOT / "backend" / ".runtime" / "pageindex_cache",
        )
    )
    data_dir: Path = field(
        default_factory=lambda: _as_path(
            "APP_DATA_DIR",
            PROJECT_ROOT / "backend" / ".runtime",
        )
    )
    knowledge_dir: Path = field(
        default_factory=lambda: _as_path(
            "KNOWLEDGE_DIR",
            PROJECT_ROOT / "data" / "knowledge",
        )
    )
    import_workers: int = field(default_factory=lambda: _as_int("IMPORT_WORKERS", 1))
    import_inline_default: bool = field(default_factory=lambda: _as_bool("IMPORT_INLINE_DEFAULT", False))
    default_namespace: str = field(default_factory=lambda: os.getenv("DEFAULT_NAMESPACE", "default"))

    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3"))
    embedding_dimension: int = field(default_factory=lambda: _as_int("EMBEDDING_DIMENSION", 1024))
    embedding_device: str = field(default_factory=lambda: os.getenv("EMBEDDING_DEVICE", "auto"))
    embedding_enable_dense: bool = field(default_factory=lambda: _as_bool("EMBEDDING_ENABLE_DENSE", True))
    embedding_enable_sparse: bool = field(default_factory=lambda: _as_bool("EMBEDDING_ENABLE_SPARSE", True))
    embedding_batch_size: int = field(default_factory=lambda: _as_int("EMBEDDING_BATCH_SIZE", 8))
    model_offline_only: bool = field(default_factory=lambda: _as_bool("MODEL_OFFLINE_ONLY", True))
    model_cache_dir: Path = field(
        default_factory=lambda: _as_path(
            "MODEL_CACHE_DIR",
            PROJECT_ROOT / "models" / "bge-m3",
        )
    )
    reranker_model: str = field(default_factory=lambda: os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3"))
    reranker_enabled: bool = field(default_factory=lambda: _as_bool("RERANKER_ENABLED", True))
    reranker_top_n: int = field(default_factory=lambda: _as_int("RERANKER_TOP_N", 20))
    reranker_cache_dir: Path = field(
        default_factory=lambda: _as_path(
            "RERANKER_CACHE_DIR",
            PROJECT_ROOT / "models",
        )
    )

    benchmark_enabled: bool = field(default_factory=lambda: _as_bool("BENCHMARK_ENABLED", False))


def _apply_process_env(settings: Settings) -> None:
    if settings.model_offline_only:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        os.environ.setdefault("HF_DATASETS_OFFLINE", "1")


def get_settings() -> Settings:
    settings = Settings()
    _apply_process_env(settings)
    settings.pageindex_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.knowledge_dir.mkdir(parents=True, exist_ok=True)
    settings.model_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.reranker_cache_dir.mkdir(parents=True, exist_ok=True)
    return settings
