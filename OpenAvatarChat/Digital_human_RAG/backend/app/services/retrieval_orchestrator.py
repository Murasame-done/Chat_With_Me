"""Unified retrieval routing with Redis-backed knowledge registry."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.app.services.knowledge_registry import KnowledgeBaseRecord, KnowledgeRegistry
from backend.app.services.milvus_adapter import MilvusAdapter
from backend.app.services.pageindex_adapter import PageIndexAdapter


LONG_DOC_TYPES = {"manual", "guide", "book", "policy", "long_doc"}
MEMORY_TYPES = {"memory", "profile", "recent_context"}


class RetrievalOrchestrator:
    def __init__(
        self,
        milvus: MilvusAdapter,
        pageindex: PageIndexAdapter,
        registry: KnowledgeRegistry,
    ) -> None:
        self.milvus = milvus
        self.pageindex = pageindex
        self.registry = registry

    def create_base(
        self,
        *,
        name: str,
        description: str | None,
        namespace: str,
        route: str,
        knowledge_type: str,
        tags: list[str],
    ) -> KnowledgeBaseRecord:
        if route == "auto":
            route = "hybrid" if knowledge_type in LONG_DOC_TYPES else "milvus"
        base = KnowledgeBaseRecord(
            base_id=f"kb_{uuid4().hex[:10]}",
            name=name,
            description=description,
            namespace=namespace,
            route=route,
            knowledge_type=knowledge_type,
            tags=list(tags),
        )
        self.registry.register_base(base)
        return base

    def get_base(self, base_id: str) -> KnowledgeBaseRecord | None:
        return self.registry.get_base(base_id)

    def get_base_status(self, base_id: str) -> dict[str, Any]:
        base = self.get_base(base_id)
        if not base:
            return {
                "base_id": base_id,
                "status": "missing",
                "route": "unknown",
                "document_count": 0,
                "pageindex_cache_count": 0,
            }
        milvus_status = self.milvus.base_status(base_id)
        pageindex_status = self.pageindex.base_status(base_id)
        return {
            "base_id": base.base_id,
            "status": "ready",
            "route": base.route,
            "document_count": milvus_status.get("document_count", 0),
            "pageindex_cache_count": pageindex_status.get("pageindex_cache_count", 0),
        }

    def ingest_documents(self, base_id: str, documents: list[dict[str, Any]]) -> dict[str, Any]:
        base = self.get_base(base_id)
        if not base:
            raise KeyError(f"Unknown knowledge base: {base_id}")

        existing_docs = self.registry.get_documents(base_id)
        normalized = []
        for index, document in enumerate(documents, start=1):
            suffix = index + len(existing_docs)
            normalized.append(
                {
                    "id": f"{base_id}_doc_{suffix}",
                    **document,
                }
            )

        milvus_count = 0
        pageindex_count = 0
        if base.route in {"milvus", "hybrid"}:
            milvus_count = self.milvus.ingest_documents(base_id, base.namespace, normalized)
        if base.route in {"pageindex", "hybrid"}:
            pageindex_count = self.pageindex.ingest_documents(base_id, normalized)

        return {
            "base_id": base.base_id,
            "route": base.route,
            "ingested_count": max(milvus_count, pageindex_count),
            "pageindex_cache_count": pageindex_count,
        }

    def enqueue_import_job(
        self,
        *,
        base_id: str,
        source_dir: str | None,
        files: list[str],
        inline: bool,
    ) -> dict[str, Any]:
        job = self.registry.create_import_job(base_id=base_id, source_dir=source_dir, files=files)
        if inline:
            return self.process_import_job(job["job_id"])
        return job

    def process_import_job(self, job_id: str) -> dict[str, Any]:
        job = self.registry.get_import_job(job_id)
        if not job:
            raise KeyError(job_id)
        base = self.get_base(job["base_id"])
        if not base:
            raise KeyError(job["base_id"])

        files = job["files"]
        if job.get("source_dir"):
            source_dir = Path(job["source_dir"])
            files = [str(path) for path in sorted(source_dir.glob("*.md"))]

        documents = []
        for file_path in files:
            path = Path(file_path)
            if path.suffix.lower() != ".md":
                self.registry.update_import_job(
                    job_id,
                    status="failed",
                    error_code="UNSUPPORTED_FILE",
                    details={"file": file_path},
                )
                return self.registry.get_import_job(job_id) or job
            documents.append(
                {
                    "title": path.stem,
                    "content": path.read_text(encoding="utf-8"),
                    "source_path": str(path),
                    "metadata": {"content_hash": __import__("hashlib").sha256(path.read_bytes()).hexdigest()},
                }
            )

        self.registry.update_import_job(job_id, status="running")
        result = self.ingest_documents(base.base_id, documents)
        ingested_ids = [document["source_path"] for document in documents]
        return self.registry.update_import_job(
            job_id,
            status="completed",
            ingested_documents=ingested_ids,
            details=result,
        )

    def _should_use_pageindex(self, *, mode: str, knowledge_type: str | None, document_scope: str | None) -> bool:
        if mode == "pageindex":
            return True
        if knowledge_type in MEMORY_TYPES:
            return False
        return mode == "hybrid" or knowledge_type in LONG_DOC_TYPES or document_scope == "long_doc"

    def query(
        self,
        *,
        query: str,
        mode: str = "auto",
        knowledge_type: str | None = None,
        document_scope: str | None = None,
        filters: dict[str, Any] | None = None,
        top_k: int = 5,
        pageindex_top_k: int = 3,
        debug_trace: bool = False,
    ) -> dict[str, Any]:
        filters = filters or {}
        base_id = filters.get("base_id")
        base = self.get_base(base_id) if base_id else None
        namespace = base.namespace if base else filters.get("namespace") or "default"

        memory_hits: list[dict[str, Any]] = []
        knowledge_hits: list[dict[str, Any]] = []
        pageindex_hits: list[dict[str, Any]] = []
        selected_node_ids: list[str] = []
        trace: dict[str, Any] = {
            "route_decisions": [],
            "selected_base": base_id,
            "candidate_documents": [doc.document_id for doc in self.registry.get_documents(base_id)] if base_id else [],
            "pageindex_selected_nodes": [],
            "milvus": {},
            "rerank": {},
        }

        route_used = mode
        if knowledge_type in MEMORY_TYPES:
            memory_hits = self.milvus.query(
                query,
                namespace=namespace,
                top_k=top_k,
                filters=filters,
                memory_only=True,
            )
            trace["route_decisions"].append("memory")
            route_used = "memory"
        else:
            if mode == "auto":
                mode = "hybrid" if self._should_use_pageindex(mode="hybrid", knowledge_type=knowledge_type, document_scope=document_scope) else "milvus"

            if self._should_use_pageindex(mode=mode, knowledge_type=knowledge_type, document_scope=document_scope):
                pageindex_response = self.pageindex.query(query, top_k=pageindex_top_k, filters=filters)
                pageindex_hits = pageindex_response["results"]
                selected_node_ids = [hit["pageindex_node_id"] for hit in pageindex_hits]
                trace["route_decisions"].append("pageindex")
                trace.update(pageindex_response["trace"])

            if mode in {"milvus", "hybrid"}:
                knowledge_hits = self.milvus.query(
                    query,
                    namespace=namespace,
                    top_k=top_k,
                    filters=filters,
                    node_ids=selected_node_ids or None,
                )
                trace["route_decisions"].append("milvus")
                trace["milvus"] = {
                    "node_filter_count": len(selected_node_ids),
                    "result_count": len(knowledge_hits),
                }
            route_used = mode

        source_breakdown = {
            "memory_hits": len(memory_hits),
            "knowledge_hits": len(knowledge_hits),
            "pageindex_hits": len(pageindex_hits),
        }
        return {
            "memory_hits": memory_hits,
            "knowledge_hits": knowledge_hits,
            "pageindex_hits": pageindex_hits,
            "trace": trace if debug_trace else {"route_decisions": trace["route_decisions"]},
            "route_used": route_used,
            "source_breakdown": source_breakdown,
        }

    def debug_query_milvus(
        self,
        *,
        query: str,
        filters: dict[str, Any] | None = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        filters = filters or {}
        base = self.get_base(filters.get("base_id")) if filters.get("base_id") else None
        namespace = base.namespace if base else "default"
        hits = self.milvus.query(query, namespace=namespace, top_k=top_k, filters=filters)
        return {
            "route_used": "milvus",
            "memory_hits": [],
            "knowledge_hits": hits,
            "pageindex_hits": [],
            "trace": {"route_decisions": ["milvus"]},
            "source_breakdown": {"memory_hits": 0, "knowledge_hits": len(hits), "pageindex_hits": 0},
        }

    def debug_query_pageindex(
        self,
        *,
        query: str,
        filters: dict[str, Any] | None = None,
        top_k: int = 3,
    ) -> dict[str, Any]:
        result = self.pageindex.query(query, top_k=top_k, filters=filters or {})
        return {
            "route_used": "pageindex",
            "memory_hits": [],
            "knowledge_hits": [],
            "pageindex_hits": result["results"],
            "trace": result["trace"],
            "source_breakdown": {"memory_hits": 0, "knowledge_hits": 0, "pageindex_hits": len(result["results"])},
        }
