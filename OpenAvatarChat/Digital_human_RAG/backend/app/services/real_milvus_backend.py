"""Milvus 2.6.x backend with schema validation and hybrid retrieval."""

from __future__ import annotations

import json
from dataclasses import dataclass
from time import time
from typing import Any
from uuid import uuid4

from pymilvus import (
    AnnSearchRequest,
    Collection,
    CollectionSchema,
    DataType,
    FieldSchema,
    MilvusClient,
    RRFRanker,
    WeightedRanker,
    connections,
    db,
    utility,
)

from backend.app.config import Settings
from backend.app.services.embedding_runtime import get_embedding_runtime, get_reranker_runtime
from backend.app.services.exceptions import MilvusServiceError
from backend.app.services.health_registry import HealthRegistry
from backend.app.services.knowledge_registry import file_digest
from backend.app.services.markdown_index import parse_markdown_document
from backend.app.services.redis_store import RedisStateStore


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


@dataclass(slots=True)
class PreparedDocument:
    sections: list[dict[str, Any]]
    chunks: list[dict[str, Any]]


class RealMilvusBackend:
    def __init__(
        self,
        settings: Settings,
        *,
        redis_store: RedisStateStore | None = None,
        health_registry: HealthRegistry | None = None,
    ) -> None:
        self.settings = settings
        self.redis_store = redis_store
        self.health_registry = health_registry
        self.alias = f"digital_human_{uuid4().hex[:8]}"
        self.embedding_runtime = get_embedding_runtime(settings)
        self.reranker_runtime = get_reranker_runtime(settings)
        self.client = self._build_client()
        self._connect()
        self.section_collection = self._ensure_section_collection()
        self.chunk_collection = self._ensure_chunk_collection()
        self.memory_collection = self._ensure_memory_collection()
        self._publish_schema_registry()

    def _uri(self) -> str:
        scheme = "https" if self.settings.milvus_secure else "http"
        return f"{scheme}://{self.settings.milvus_host}:{self.settings.milvus_port}"

    def _build_client(self) -> MilvusClient:
        kwargs: dict[str, Any] = {
            "uri": self._uri(),
            "db_name": self.settings.milvus_database,
            "timeout": 10,
        }
        if self.settings.milvus_token:
            kwargs["token"] = self.settings.milvus_token
        else:
            kwargs["user"] = self.settings.milvus_user or ""
            kwargs["password"] = self.settings.milvus_password or ""
        return MilvusClient(**kwargs)

    def _connect(self) -> None:
        connect_kwargs: dict[str, Any] = {
            "alias": self.alias,
            "host": self.settings.milvus_host,
            "port": self.settings.milvus_port,
            "secure": self.settings.milvus_secure,
            "db_name": self.settings.milvus_database,
        }
        bootstrap_kwargs = dict(connect_kwargs)
        bootstrap_kwargs["alias"] = f"{self.alias}_bootstrap"
        bootstrap_kwargs["db_name"] = ""
        if self.settings.milvus_token:
            connect_kwargs["token"] = self.settings.milvus_token
            bootstrap_kwargs["token"] = self.settings.milvus_token
        else:
            connect_kwargs["user"] = self.settings.milvus_user or ""
            connect_kwargs["password"] = self.settings.milvus_password or ""
            bootstrap_kwargs["user"] = self.settings.milvus_user or ""
            bootstrap_kwargs["password"] = self.settings.milvus_password or ""

        try:
            connections.connect(**bootstrap_kwargs)
            existing_databases = db.list_database(using=bootstrap_kwargs["alias"])
            if self.settings.milvus_database not in existing_databases:
                db.create_database(self.settings.milvus_database, using=bootstrap_kwargs["alias"])
            connections.connect(**connect_kwargs)
            db.using_database(self.settings.milvus_database, using=self.alias)
            utility.list_collections(using=self.alias)
            if self.health_registry:
                self.health_registry.mark_success(
                    "milvus",
                    details={
                        "host": self.settings.milvus_host,
                        "port": self.settings.milvus_port,
                        "database": self.settings.milvus_database,
                    },
                )
        except Exception as exc:  # pragma: no cover - depends on external service
            if self.health_registry:
                self.health_registry.mark_failure(
                    "milvus",
                    error_code="CONNECT_FAILED",
                    details={"reason": str(exc)},
                    configured=True,
                )
            raise MilvusServiceError(
                code="MILVUS_CONNECT_FAILED",
                message="Failed to connect to Milvus.",
                status_code=503,
                details={"reason": str(exc), "database": self.settings.milvus_database},
            ) from exc

    def probe(self) -> dict[str, Any]:
        databases = self.client.list_databases()
        return {
            "uri": self._uri(),
            "database": self.settings.milvus_database,
            "databases": databases,
        }

    def _string_field(
        self,
        name: str,
        max_length: int,
        *,
        is_primary: bool = False,
        partition_key: bool = False,
    ) -> FieldSchema:
        try:
            return FieldSchema(
                name=name,
                dtype=DataType.VARCHAR,
                max_length=max_length,
                is_primary=is_primary,
                is_partition_key=partition_key,
            )
        except TypeError:
            return FieldSchema(
                name=name,
                dtype=DataType.VARCHAR,
                max_length=max_length,
                is_primary=is_primary,
            )

    def _section_fields(self) -> list[FieldSchema]:
        return [
            self._string_field("id", 256, is_primary=True),
            self._string_field("schema_version", 64),
            self._string_field("namespace", 128, partition_key=True),
            self._string_field("base_id", 128),
            self._string_field("document_id", 256),
            self._string_field("node_id", 256),
            self._string_field("parent_node_id", 256),
            FieldSchema(name="level", dtype=DataType.INT64),
            self._string_field("tree_path", 2048),
            self._string_field("title", 1024),
            self._string_field("summary", 8192),
            self._string_field("content", 65535),
            self._string_field("heading_path", 2048),
            self._string_field("source_path", 2048),
            self._string_field("source_hash", 256),
            FieldSchema(name="created_at", dtype=DataType.INT64),
            FieldSchema(name="updated_at", dtype=DataType.INT64),
            FieldSchema(name="line_start", dtype=DataType.INT64),
            FieldSchema(name="line_end", dtype=DataType.INT64),
            FieldSchema(name="dense_vec", dtype=DataType.FLOAT_VECTOR, dim=self.settings.embedding_dimension),
            FieldSchema(name="sparse_vec", dtype=DataType.SPARSE_FLOAT_VECTOR),
            self._string_field("metadata_json", 16384),
        ]

    def _chunk_fields(self) -> list[FieldSchema]:
        return [
            self._string_field("id", 256, is_primary=True),
            self._string_field("schema_version", 64),
            self._string_field("namespace", 128, partition_key=True),
            self._string_field("base_id", 128),
            self._string_field("document_id", 256),
            self._string_field("node_id", 256),
            self._string_field("parent_node_id", 256),
            self._string_field("section_id", 256),
            FieldSchema(name="chunk_index", dtype=DataType.INT64),
            self._string_field("heading_path", 2048),
            self._string_field("source_path", 2048),
            self._string_field("source_hash", 256),
            FieldSchema(name="created_at", dtype=DataType.INT64),
            FieldSchema(name="updated_at", dtype=DataType.INT64),
            FieldSchema(name="line_start", dtype=DataType.INT64),
            FieldSchema(name="line_end", dtype=DataType.INT64),
            FieldSchema(name="char_start", dtype=DataType.INT64),
            FieldSchema(name="char_end", dtype=DataType.INT64),
            self._string_field("content", 65535),
            FieldSchema(name="dense_vec", dtype=DataType.FLOAT_VECTOR, dim=self.settings.embedding_dimension),
            FieldSchema(name="sparse_vec", dtype=DataType.SPARSE_FLOAT_VECTOR),
            self._string_field("metadata_json", 16384),
        ]

    def _memory_fields(self) -> list[FieldSchema]:
        return [
            self._string_field("id", 256, is_primary=True),
            self._string_field("schema_version", 64),
            self._string_field("event_id", 256),
            self._string_field("user_id", 128, partition_key=True),
            self._string_field("session_id", 128),
            self._string_field("turn_id", 128),
            self._string_field("memory_kind", 128),
            self._string_field("memory_type", 128),
            self._string_field("text", 8192),
            FieldSchema(name="created_at", dtype=DataType.INT64),
            FieldSchema(name="updated_at", dtype=DataType.INT64),
            FieldSchema(name="dense_vec", dtype=DataType.FLOAT_VECTOR, dim=self.settings.embedding_dimension),
            FieldSchema(name="sparse_vec", dtype=DataType.SPARSE_FLOAT_VECTOR),
            self._string_field("metadata_json", 16384),
        ]

    def _ensure_section_collection(self) -> Collection:
        return self._ensure_collection(
            self.settings.milvus_section_collection,
            self._section_fields(),
            description="Digital human section nodes",
        )

    def _ensure_chunk_collection(self) -> Collection:
        return self._ensure_collection(
            self.settings.milvus_chunk_collection,
            self._chunk_fields(),
            description="Digital human chunk nodes",
        )

    def _ensure_memory_collection(self) -> Collection:
        return self._ensure_collection(
            self.settings.milvus_memory_collection,
            self._memory_fields(),
            description="Digital human long-term memory",
        )

    def _validate_schema(self, collection: Collection, expected_fields: list[FieldSchema]) -> None:
        existing = {field.name: field for field in collection.schema.fields}
        for field in expected_fields:
            if field.name not in existing:
                raise MilvusServiceError(
                    code="MILVUS_SCHEMA_MISMATCH",
                    message="Milvus collection schema does not match the expected fields.",
                    status_code=500,
                    details={"collection": collection.name, "missing_field": field.name},
                )
        dense_field = existing.get("dense_vec")
        if dense_field is not None:
            params = getattr(dense_field, "params", {}) or {}
            dim = params.get("dim")
            if dim is not None and int(dim) != self.settings.embedding_dimension:
                raise MilvusServiceError(
                    code="MILVUS_DIMENSION_MISMATCH",
                    message="Embedding dimension does not match the Milvus schema.",
                    status_code=500,
                    details={
                        "collection": collection.name,
                        "expected_dimension": self.settings.embedding_dimension,
                        "actual_dimension": dim,
                    },
                )

    def _ensure_collection(
        self,
        name: str,
        fields: list[FieldSchema],
        *,
        description: str,
    ) -> Collection:
        if utility.has_collection(name, using=self.alias):
            collection = Collection(name, using=self.alias)
            self._validate_schema(collection, fields)
        else:
            schema = CollectionSchema(fields=fields, description=description, enable_dynamic_field=False)
            collection = Collection(name=name, schema=schema, using=self.alias)

        self._ensure_indexes(collection)
        collection.load()
        return collection

    def _publish_schema_registry(self) -> None:
        if self.redis_store is None:
            return
        for collection in (self.section_collection, self.chunk_collection, self.memory_collection):
            self.redis_store.set_json(
                f"schema:milvus:{collection.name}",
                {
                    "collection": collection.name,
                    "schema_version": self.settings.milvus_schema_version,
                    "fields": [field.name for field in collection.schema.fields],
                    "database": self.settings.milvus_database,
                },
            )

    def _ensure_indexes(self, collection: Collection) -> None:
        existing_indexes = {index.field_name for index in collection.indexes}
        if "dense_vec" not in existing_indexes:
            collection.create_index(
                field_name="dense_vec",
                index_params={
                    "index_type": "HNSW",
                    "metric_type": "IP",
                    "params": {
                        "M": self.settings.milvus_dense_hnsw_m,
                        "efConstruction": self.settings.milvus_dense_hnsw_ef_construction,
                    },
                },
            )
        if "sparse_vec" not in existing_indexes:
            collection.create_index(
                field_name="sparse_vec",
                index_params={
                    "index_type": "SPARSE_INVERTED_INDEX",
                    "metric_type": "IP",
                    "params": {},
                },
            )

    def _normalize_row(self, row: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(row)
        metadata_json = normalized.get("metadata_json", {})
        normalized["metadata_json"] = json.dumps(metadata_json, ensure_ascii=False)[:16384]
        for key, limit in {
            "id": 256,
            "schema_version": 64,
            "namespace": 128,
            "base_id": 128,
            "document_id": 256,
            "node_id": 256,
            "parent_node_id": 256,
            "section_id": 256,
            "tree_path": 2048,
            "title": 1024,
            "summary": 8192,
            "content": 65535,
            "heading_path": 2048,
            "source_path": 2048,
            "source_hash": 256,
            "event_id": 256,
            "user_id": 128,
            "session_id": 128,
            "turn_id": 128,
            "memory_kind": 128,
            "memory_type": 128,
            "text": 8192,
        }.items():
            value = normalized.get(key)
            if isinstance(value, str):
                normalized[key] = value[:limit]
        normalized.setdefault("sparse_vec", {})
        return normalized

    def _verify_dense_dimension(self, vector: list[float]) -> None:
        if len(vector) != self.settings.embedding_dimension:
            raise MilvusServiceError(
                code="MILVUS_DIMENSION_MISMATCH",
                message="Embedding dimension does not match configured Milvus dimension.",
                status_code=500,
                details={
                    "expected_dimension": self.settings.embedding_dimension,
                    "actual_dimension": len(vector),
                },
            )

    def _build_sections_and_chunks(
        self,
        *,
        namespace: str,
        base_id: str,
        document_id: str,
        title: str,
        content: str,
        source_path: str | None,
        source_hash: str,
        metadata: dict[str, Any],
    ) -> PreparedDocument:
        sections: list[dict[str, Any]] = []
        chunks: list[dict[str, Any]] = []
        nodes = parse_markdown_document(title=title, content=content)
        now = int(time())
        for node in nodes:
            section_id = f"{document_id}::section::{node.node_id}"
            sections.append(
                {
                    "id": section_id,
                    "schema_version": self.settings.milvus_schema_version,
                    "namespace": namespace,
                    "base_id": base_id,
                    "document_id": document_id,
                    "node_id": node.node_id,
                    "parent_node_id": node.parent_node_id or "",
                    "level": node.level,
                    "tree_path": node.tree_path,
                    "title": node.title,
                    "summary": node.summary,
                    "content": node.text,
                    "heading_path": node.heading_path,
                    "source_path": source_path or "",
                    "source_hash": source_hash,
                    "created_at": now,
                    "updated_at": now,
                    "line_start": node.line_start,
                    "line_end": node.line_end,
                    "metadata_json": metadata,
                }
            )
            chunk_size = 500
            overlap = 80
            start = 0
            chunk_index = 0
            while start < len(node.text):
                end = min(len(node.text), start + chunk_size)
                content_piece = node.text[start:end].strip()
                if content_piece:
                    chunk_index += 1
                    chunks.append(
                        {
                            "id": f"{section_id}::chunk::{chunk_index}",
                            "schema_version": self.settings.milvus_schema_version,
                            "namespace": namespace,
                            "base_id": base_id,
                            "document_id": document_id,
                            "node_id": node.node_id,
                            "parent_node_id": node.parent_node_id or "",
                            "section_id": section_id,
                            "chunk_index": chunk_index,
                            "heading_path": node.heading_path,
                            "source_path": source_path or "",
                            "source_hash": source_hash,
                            "created_at": now,
                            "updated_at": now,
                            "line_start": node.line_start,
                            "line_end": node.line_end,
                            "char_start": start,
                            "char_end": end,
                            "content": content_piece,
                            "metadata_json": metadata,
                        }
                    )
                if end >= len(node.text):
                    break
                start = max(end - overlap, start + 1)
        return PreparedDocument(sections=sections, chunks=chunks)

    def upsert_document(
        self,
        *,
        namespace: str,
        base_id: str,
        document_id: str,
        title: str,
        content: str,
        source_path: str | None,
        metadata: dict[str, Any],
    ) -> None:
        source_hash = metadata.get("content_hash", "")
        if not source_hash and source_path:
            try:
                source_hash = file_digest(__import__("pathlib").Path(source_path))
            except Exception:
                source_hash = ""
        prepared = self._build_sections_and_chunks(
            namespace=namespace,
            base_id=base_id,
            document_id=document_id,
            title=title,
            content=content,
            source_path=source_path,
            source_hash=source_hash,
            metadata=metadata,
        )
        section_texts = [f"{item['title']}\n{item['summary']}\n{item['content']}" for item in prepared.sections]
        chunk_texts = [item["content"] for item in prepared.chunks]
        section_embeddings = self.embedding_runtime.encode(section_texts)
        chunk_embeddings = self.embedding_runtime.encode(chunk_texts)
        for item, dense, sparse in zip(prepared.sections, section_embeddings.dense, section_embeddings.sparse):
            self._verify_dense_dimension(dense)
            item["dense_vec"] = dense
            item["sparse_vec"] = sparse
        for item, dense, sparse in zip(prepared.chunks, chunk_embeddings.dense, chunk_embeddings.sparse):
            self._verify_dense_dimension(dense)
            item["dense_vec"] = dense
            item["sparse_vec"] = sparse

        self.delete_document(document_id=document_id, namespace=namespace)
        if prepared.sections:
            self.section_collection.insert([self._normalize_row(row) for row in prepared.sections])
        if prepared.chunks:
            self.chunk_collection.insert([self._normalize_row(row) for row in prepared.chunks])
        self.section_collection.flush()
        self.chunk_collection.flush()
        self.section_collection.load()
        self.chunk_collection.load()

    def delete_document(self, *, document_id: str, namespace: str) -> None:
        expr = f'namespace == "{_escape(namespace)}" and document_id == "{_escape(document_id)}"'
        self.section_collection.delete(expr)
        self.chunk_collection.delete(expr)

    def _chunk_output_fields(self) -> list[str]:
        return [
            "namespace",
            "base_id",
            "document_id",
            "node_id",
            "parent_node_id",
            "section_id",
            "chunk_index",
            "heading_path",
            "source_path",
            "source_hash",
            "line_start",
            "line_end",
            "char_start",
            "char_end",
            "content",
            "metadata_json",
        ]

    def _memory_output_fields(self) -> list[str]:
        return [
            "event_id",
            "user_id",
            "session_id",
            "turn_id",
            "memory_kind",
            "memory_type",
            "text",
            "created_at",
            "updated_at",
            "metadata_json",
        ]

    def _knowledge_expr(
        self,
        *,
        namespace: str,
        base_id: str | None,
        document_ids: list[str] | None,
        node_ids: list[str] | None,
        filters: dict[str, Any],
    ) -> str:
        clauses = [f'namespace == "{_escape(namespace)}"']
        if base_id:
            clauses.append(f'base_id == "{_escape(base_id)}"')
        if document_ids:
            escaped = '", "'.join(_escape(document_id) for document_id in document_ids)
            clauses.append(f'document_id in ["{escaped}"]')
        if node_ids:
            escaped = '", "'.join(_escape(node_id) for node_id in node_ids)
            clauses.append(f'node_id in ["{escaped}"]')
        if filters.get("document_id"):
            clauses.append(f'document_id == "{_escape(filters["document_id"])}"')
        if filters.get("source_path"):
            clauses.append(f'source_path == "{_escape(filters["source_path"])}"')
        return " and ".join(clauses)

    def search_knowledge(
        self,
        *,
        query: str,
        namespace: str,
        base_id: str | None,
        top_k: int,
        document_ids: list[str] | None,
        node_ids: list[str] | None,
        filters: dict[str, Any],
    ) -> list[dict[str, Any]]:
        dense_query, sparse_query = self.embedding_runtime.encode_query(query)
        self._verify_dense_dimension(dense_query)
        expr = self._knowledge_expr(
            namespace=namespace,
            base_id=base_id,
            document_ids=document_ids,
            node_ids=node_ids,
            filters=filters,
        )
        search_limit = max(top_k * 4, max(self.settings.milvus_dense_top_k, self.settings.milvus_sparse_top_k))
        requests = [
            AnnSearchRequest(
                data=[dense_query],
                anns_field="dense_vec",
                param={"metric_type": "IP", "params": {"ef": self.settings.milvus_dense_ef}},
                limit=search_limit,
                expr=expr,
            )
        ]
        if sparse_query:
            requests.append(
                AnnSearchRequest(
                    data=[sparse_query],
                    anns_field="sparse_vec",
                    param={"metric_type": "IP", "params": {}},
                    limit=search_limit,
                    expr=expr,
                )
            )
        if len(requests) == 1:
            results = self.chunk_collection.search(
                data=[dense_query],
                anns_field="dense_vec",
                param={"metric_type": "IP", "params": {"ef": self.settings.milvus_dense_ef}},
                limit=search_limit,
                expr=expr,
                output_fields=self._chunk_output_fields(),
            )
        else:
            results = self.chunk_collection.hybrid_search(
                reqs=requests,
                rerank=RRFRanker(self.settings.milvus_hybrid_rrf_k),
                limit=search_limit,
                output_fields=self._chunk_output_fields(),
            )
        parsed = self._parse_hits(results, self._chunk_output_fields())
        parsed = self._rerank(query, parsed, text_key="content")
        return [
            {
                "id": item["id"],
                "text": item.get("content", ""),
                "score": float(item.get("score", 0.0)),
                "source": "milvus_knowledge",
                "source_path": item.get("source_path"),
                "metadata": {
                    "base_id": item.get("base_id"),
                    "document_id": item.get("document_id"),
                    "node_id": item.get("node_id"),
                    "heading_path": item.get("heading_path"),
                    "line_range": [item.get("line_start"), item.get("line_end")],
                    **item.get("metadata", {}),
                },
            }
            for item in parsed[:top_k]
        ]

    def upsert_memory(
        self,
        *,
        event_id: str,
        user_id: str,
        session_id: str | None,
        turn_id: str | None,
        memory_kind: str,
        memory_type: str,
        text: str,
        metadata: dict[str, Any],
    ) -> None:
        dense_vec, sparse_vec = self.embedding_runtime.encode_query(text)
        self._verify_dense_dimension(dense_vec)
        now = int(time())
        row = {
            "id": event_id,
            "schema_version": self.settings.milvus_schema_version,
            "event_id": event_id,
            "user_id": user_id,
            "session_id": session_id or "",
            "turn_id": turn_id or "",
            "memory_kind": memory_kind,
            "memory_type": memory_type,
            "text": text,
            "created_at": now,
            "updated_at": now,
            "dense_vec": dense_vec,
            "sparse_vec": sparse_vec,
            "metadata_json": metadata,
        }
        self.memory_collection.insert([self._normalize_row(row)])
        self.memory_collection.flush()
        self.memory_collection.load()

    def search_memory(
        self,
        *,
        query: str,
        user_id: str,
        memory_type: str | None,
        top_k: int,
    ) -> list[dict[str, Any]]:
        dense_query, sparse_query = self.embedding_runtime.encode_query(query)
        self._verify_dense_dimension(dense_query)
        clauses = [f'user_id == "{_escape(user_id)}"']
        if memory_type:
            clauses.append(f'memory_type == "{_escape(memory_type)}"')
        expr = " and ".join(clauses)
        search_limit = max(top_k * 4, max(self.settings.milvus_dense_top_k, self.settings.milvus_sparse_top_k))
        requests = [
            AnnSearchRequest(
                data=[dense_query],
                anns_field="dense_vec",
                param={"metric_type": "IP", "params": {"ef": self.settings.milvus_dense_ef}},
                limit=search_limit,
                expr=expr,
            )
        ]
        if sparse_query:
            requests.append(
                AnnSearchRequest(
                    data=[sparse_query],
                    anns_field="sparse_vec",
                    param={"metric_type": "IP", "params": {}},
                    limit=search_limit,
                    expr=expr,
                )
            )
        if len(requests) == 1:
            results = self.memory_collection.search(
                data=[dense_query],
                anns_field="dense_vec",
                param={"metric_type": "IP", "params": {"ef": self.settings.milvus_dense_ef}},
                limit=search_limit,
                expr=expr,
                output_fields=self._memory_output_fields(),
            )
        else:
            results = self.memory_collection.hybrid_search(
                reqs=requests,
                rerank=WeightedRanker(1.0, 1.0),
                limit=search_limit,
                output_fields=self._memory_output_fields(),
            )
        parsed = self._parse_hits(results, self._memory_output_fields())
        parsed = self._rerank(query, parsed, text_key="text")
        return [
            {
                "id": item["id"],
                "text": item.get("text", ""),
                "score": float(item.get("score", 0.0)),
                "source": "milvus_memory",
                "metadata": {
                    "event_id": item.get("event_id"),
                    "session_id": item.get("session_id"),
                    "turn_id": item.get("turn_id"),
                    "memory_kind": item.get("memory_kind"),
                    "memory_type": item.get("memory_type"),
                    **item.get("metadata", {}),
                },
            }
            for item in parsed[:top_k]
        ]

    def _rerank(self, query: str, hits: list[dict[str, Any]], *, text_key: str) -> list[dict[str, Any]]:
        if not hits:
            return hits
        if not self.settings.reranker_enabled or self.reranker_runtime.model_path is None:
            return hits
        limit = min(len(hits), self.settings.reranker_top_n)
        passages = [hit.get(text_key, "") for hit in hits[:limit]]
        scores = self.reranker_runtime.score(query, passages)
        reranked = list(hits)
        for hit, rerank_score in zip(reranked[:limit], scores):
            hit["score"] = float(rerank_score)
        reranked[:limit] = sorted(reranked[:limit], key=lambda item: item.get("score", 0.0), reverse=True)
        return reranked

    def _parse_hits(self, results: Any, output_fields: list[str]) -> list[dict[str, Any]]:
        parsed: list[dict[str, Any]] = []
        for group in results:
            for hit in group:
                entity = getattr(hit, "entity", {})
                entity_get = entity.get if hasattr(entity, "get") else lambda key, default=None: getattr(entity, key, default)
                row = {
                    "id": str(hit.id),
                    "score": float(getattr(hit, "distance", 0.0)),
                }
                for field_name in output_fields:
                    row[field_name] = entity_get(field_name)
                metadata_json = entity_get("metadata_json")
                if metadata_json:
                    try:
                        row["metadata"] = json.loads(metadata_json)
                    except Exception:
                        row["metadata"] = {}
                else:
                    row["metadata"] = {}
                parsed.append(row)
        return parsed
