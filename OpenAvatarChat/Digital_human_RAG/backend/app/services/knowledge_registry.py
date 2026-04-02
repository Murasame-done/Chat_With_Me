"""Redis-backed knowledge base and import job registry."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.app.services.redis_store import RedisStateStore


@dataclass(slots=True)
class KnowledgeBaseRecord:
    base_id: str
    name: str
    description: str | None
    namespace: str
    route: str
    knowledge_type: str
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class KnowledgeDocumentRecord:
    document_id: str
    base_id: str
    title: str
    source_path: str | None
    content_hash: str
    metadata: dict[str, Any] = field(default_factory=dict)


class KnowledgeRegistry:
    def __init__(self, store: RedisStateStore) -> None:
        self.store = store

    def register_base(self, record: KnowledgeBaseRecord) -> None:
        self.store.set_json(f"kb:base:{record.base_id}", asdict(record))

    def get_base(self, base_id: str) -> KnowledgeBaseRecord | None:
        payload = self.store.get_json(f"kb:base:{base_id}")
        return KnowledgeBaseRecord(**payload) if payload else None

    def register_document(self, record: KnowledgeDocumentRecord) -> None:
        self.store.hset_json(f"kb:docs:{record.base_id}", record.document_id, asdict(record))
        self.store.set_json(f"kb:doc:{record.document_id}", asdict(record))

    def get_documents(self, base_id: str) -> list[KnowledgeDocumentRecord]:
        rows = self.store.hgetall_json(f"kb:docs:{base_id}")
        return [KnowledgeDocumentRecord(**payload) for payload in rows.values()]

    def get_document(self, document_id: str) -> KnowledgeDocumentRecord | None:
        payload = self.store.get_json(f"kb:doc:{document_id}")
        return KnowledgeDocumentRecord(**payload) if payload else None

    def create_import_job(
        self,
        *,
        base_id: str,
        source_dir: str | None,
        files: list[str],
    ) -> dict[str, Any]:
        job_id = f"job_{uuid4().hex[:12]}"
        payload = {
            "job_id": job_id,
            "base_id": base_id,
            "status": "queued",
            "source_dir": source_dir,
            "files": files,
            "ingested_documents": [],
            "error_code": None,
            "details": {},
        }
        self.store.set_json(f"job:{job_id}", payload)
        self.store.lpush_json("job:queue", payload)
        return payload

    def update_import_job(self, job_id: str, **updates: Any) -> dict[str, Any]:
        payload = self.get_import_job(job_id)
        if payload is None:
            raise KeyError(job_id)
        payload.update(updates)
        self.store.set_json(f"job:{job_id}", payload)
        return payload

    def get_import_job(self, job_id: str) -> dict[str, Any] | None:
        return self.store.get_json(f"job:{job_id}")

    def list_queued_jobs(self) -> list[dict[str, Any]]:
        return self.store.lrange_json("job:queue", 0, -1)


def file_digest(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()
