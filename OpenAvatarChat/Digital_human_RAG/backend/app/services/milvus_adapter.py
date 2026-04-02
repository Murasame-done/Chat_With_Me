"""Milvus service facade backed by Redis state and a real vector backend."""

from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from backend.app.config import Settings
from backend.app.services.exceptions import MilvusServiceError
from backend.app.services.health_registry import HealthRegistry
from backend.app.services.knowledge_registry import KnowledgeDocumentRecord, KnowledgeRegistry
from backend.app.services.real_milvus_backend import RealMilvusBackend
from backend.app.services.redis_store import RedisStateStore


class MilvusAdapter:
    def __init__(
        self,
        *,
        settings: Settings,
        store: RedisStateStore,
        registry: KnowledgeRegistry,
        health_registry: HealthRegistry | None = None,
        backend: Any | None = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.registry = registry
        self.health_registry = health_registry
        self.real_backend = backend
        self.startup_error: Exception | None = None
        if self.real_backend is None and settings.milvus_enabled:
            try:
                self.real_backend = RealMilvusBackend(
                    settings,
                    redis_store=store,
                    health_registry=health_registry,
                )
            except Exception as exc:
                self.startup_error = exc
                self.real_backend = None
                if self.health_registry:
                    self.health_registry.mark_failure(
                        "milvus",
                        error_code="STARTUP_FAILED",
                        details={"reason": str(exc)},
                        configured=True,
                    )

    def ingest_documents(self, base_id: str, namespace: str, documents: list[dict[str, Any]]) -> int:
        if not self.real_backend:
            raise MilvusServiceError(
                code="MILVUS_NOT_READY",
                message="Milvus is not configured or not ready.",
                status_code=503,
                details={"base_id": base_id, "reason": str(self.startup_error) if self.startup_error else None},
            )
        for document in documents:
            metadata = dict(document.get("metadata", {}))
            record = KnowledgeDocumentRecord(
                document_id=document["id"],
                base_id=base_id,
                title=document.get("title", document["id"]),
                source_path=document.get("source_path"),
                content_hash=metadata.get("content_hash", ""),
                metadata=metadata,
            )
            self.registry.register_document(record)
            self.real_backend.upsert_document(
                namespace=namespace,
                base_id=base_id,
                document_id=document["id"],
                title=document.get("title", document["id"]),
                content=document.get("content") or document.get("title", ""),
                source_path=document.get("source_path"),
                metadata={"base_id": base_id, **metadata},
            )
        return len(documents)

    def base_status(self, base_id: str) -> dict[str, Any]:
        documents = self.registry.get_documents(base_id)
        return {
            "base_id": base_id,
            "status": "ready" if self.real_backend else "degraded",
            "document_count": len(documents),
        }

    def query(
        self,
        query: str,
        *,
        namespace: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
        memory_only: bool = False,
        node_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        if not self.real_backend:
            raise MilvusServiceError(
                code="MILVUS_NOT_READY",
                message="Milvus is not configured or not ready.",
                status_code=503,
                details={"reason": str(self.startup_error) if self.startup_error else None},
            )
        filters = filters or {}
        if memory_only:
            user_id = filters.get("user_id")
            if not user_id:
                return []
            return self.real_backend.search_memory(
                query=query,
                user_id=user_id,
                memory_type=filters.get("memory_type"),
                top_k=top_k,
            )
        base_id = filters.get("base_id")
        document_ids = [record.document_id for record in self.registry.get_documents(base_id)] if base_id else None
        return self.real_backend.search_knowledge(
            query=query,
            namespace=namespace,
            base_id=base_id,
            top_k=top_k,
            document_ids=document_ids,
            node_ids=node_ids,
            filters=filters,
        )

    def _user_profile_key(self, user_id: str) -> str:
        return f"user_profile:{user_id}"

    def _user_risk_key(self, user_id: str) -> str:
        return f"user_risk:{user_id}"

    def _user_recent_key(self, user_id: str) -> str:
        return f"user_recent:{user_id}"

    def _event_stream_key(self, user_id: str) -> str:
        return f"memory:event:{user_id}"

    def load_context(self, user_id: str | None) -> dict[str, Any]:
        if not user_id:
            return {
                "user_profile": {},
                "risk_history": [],
                "episodic_memory": [],
            }
        return {
            "user_profile": deepcopy(self.store.get_json(self._user_profile_key(user_id), default={})),
            "risk_history": deepcopy(self.store.get_json(self._user_risk_key(user_id), default=[])),
            "episodic_memory": deepcopy(self.store.get_json(self._user_recent_key(user_id), default=[])),
        }

    def _append_recent(self, user_id: str, row: dict[str, Any]) -> None:
        recent = self.store.get_json(self._user_recent_key(user_id), default=[])
        recent.append(row)
        self.store.set_json(self._user_recent_key(user_id), recent[-10:])

    def _append_risk(self, user_id: str, row: dict[str, Any]) -> None:
        risk = self.store.get_json(self._user_risk_key(user_id), default=[])
        risk.append(row)
        self.store.set_json(self._user_risk_key(user_id), risk[-10:])

    def _merge_profile(self, user_id: str, payload: dict[str, Any]) -> None:
        profile = self.store.get_json(self._user_profile_key(user_id), default={})
        profile.update(payload)
        self.store.set_json(self._user_profile_key(user_id), profile)

    def _write_event(
        self,
        *,
        user_id: str,
        session_id: str | None,
        turn_id: str | None,
        memory_kind: str,
        memory_type: str,
        text: str,
        metadata: dict[str, Any],
    ) -> str:
        event_id = f"evt_{uuid4().hex[:12]}"
        payload = {
            "event_id": event_id,
            "user_id": user_id,
            "session_id": session_id,
            "turn_id": turn_id,
            "memory_kind": memory_kind,
            "memory_type": memory_type,
            "text": text,
            "metadata": metadata,
        }
        self.store.xadd_json(self._event_stream_key(user_id), payload)
        if self.real_backend:
            self.real_backend.upsert_memory(
                event_id=event_id,
                user_id=user_id,
                session_id=session_id,
                turn_id=turn_id,
                memory_kind=memory_kind,
                memory_type=memory_type,
                text=text,
                metadata=metadata,
            )
        return event_id

    def apply_output_b(
        self,
        user_id: str | None,
        output_b: dict[str, Any],
        *,
        session_id: str | None = None,
        turn_id: str | None = None,
    ) -> None:
        if not user_id:
            return

        for fact in output_b.get("memory_update", {}).get("facts_to_store", []):
            row = {
                "key": fact.get("key"),
                "value": fact.get("value"),
                "confidence": fact.get("confidence"),
            }
            self._write_event(
                user_id=user_id,
                session_id=session_id,
                turn_id=turn_id,
                memory_kind="episodic",
                memory_type="episodic_memory",
                text=f"{fact.get('key')}: {fact.get('value')}",
                metadata=fact,
            )
            self._append_recent(user_id, row)

        if output_b.get("profile_update"):
            self._write_event(
                user_id=user_id,
                session_id=session_id,
                turn_id=turn_id,
                memory_kind="profile",
                memory_type="profile_memory",
                text=str(output_b["profile_update"]),
                metadata=output_b["profile_update"],
            )
            self._merge_profile(user_id, output_b["profile_update"])

        short_term_summary = output_b.get("memory_update", {}).get("short_term_summary")
        if short_term_summary:
            self._write_event(
                user_id=user_id,
                session_id=session_id,
                turn_id=turn_id,
                memory_kind="summary",
                memory_type="session_summary",
                text=short_term_summary,
                metadata={"summary": short_term_summary},
            )

        risk_event = output_b.get("risk_event")
        if risk_event:
            self._write_event(
                user_id=user_id,
                session_id=session_id,
                turn_id=turn_id,
                memory_kind="risk",
                memory_type="risk_history",
                text=risk_event.get("summary", "risk_event"),
                metadata=risk_event,
            )
            self._append_risk(user_id, risk_event)
