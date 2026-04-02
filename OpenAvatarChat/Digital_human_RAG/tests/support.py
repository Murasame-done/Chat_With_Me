from __future__ import annotations

from pathlib import Path
from typing import Any

import fakeredis

from backend.app.config import get_settings
from backend.app.dependencies import build_container
from backend.app.services.deepseek_client import StaticDeepSeekProvider
from backend.app.services.markdown_index import parse_markdown_document
from backend.app.services.text_match import token_score


class InMemoryMilvusBackend:
    def __init__(self) -> None:
        self.knowledge_rows: list[dict[str, Any]] = []
        self.memory_rows: list[dict[str, Any]] = []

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
        self.knowledge_rows = [
            row
            for row in self.knowledge_rows
            if not (row["namespace"] == namespace and row["document_id"] == document_id)
        ]
        for node in parse_markdown_document(title=title, content=content):
            self.knowledge_rows.append(
                {
                    "id": f"{document_id}::{node.node_id}",
                    "namespace": namespace,
                    "base_id": base_id,
                    "document_id": document_id,
                    "node_id": node.node_id,
                    "heading_path": node.heading_path,
                    "line_range": [node.line_start, node.line_end],
                    "text": node.text,
                    "source_path": source_path,
                    "metadata": metadata,
                }
            )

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
        hits = []
        for row in self.knowledge_rows:
            if row["namespace"] != namespace:
                continue
            if base_id and row["base_id"] != base_id:
                continue
            if document_ids and row["document_id"] not in document_ids:
                continue
            if node_ids and row["node_id"] not in node_ids:
                continue
            score = token_score(query, row["text"])
            if score <= 0:
                continue
            hits.append(
                {
                    "id": row["id"],
                    "text": row["text"],
                    "score": score,
                    "source": "milvus_knowledge",
                    "source_path": row["source_path"],
                    "metadata": {
                        "base_id": row["base_id"],
                        "document_id": row["document_id"],
                        "node_id": row["node_id"],
                        "heading_path": row["heading_path"],
                        "line_range": row["line_range"],
                        **row["metadata"],
                    },
                }
            )
        return sorted(hits, key=lambda item: item["score"], reverse=True)[:top_k]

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
        self.memory_rows.append(
            {
                "id": event_id,
                "user_id": user_id,
                "session_id": session_id,
                "turn_id": turn_id,
                "memory_kind": memory_kind,
                "memory_type": memory_type,
                "text": text,
                "metadata": metadata,
            }
        )

    def search_memory(
        self,
        *,
        query: str,
        user_id: str,
        memory_type: str | None,
        top_k: int,
    ) -> list[dict[str, Any]]:
        hits = []
        for row in self.memory_rows:
            if row["user_id"] != user_id:
                continue
            if memory_type and row["memory_type"] != memory_type:
                continue
            score = token_score(query, row["text"])
            if score <= 0:
                continue
            hits.append(
                {
                    "id": row["id"],
                    "text": row["text"],
                    "score": score,
                    "source": "milvus_memory",
                    "metadata": {
                        "session_id": row["session_id"],
                        "turn_id": row["turn_id"],
                        "memory_kind": row["memory_kind"],
                        "memory_type": row["memory_type"],
                        **row["metadata"],
                    },
                }
            )
        return sorted(hits, key=lambda item: item["score"], reverse=True)[:top_k]


def build_test_container(tmp_path: Path):
    settings = get_settings()
    settings.env = "test"
    settings.schema_version = "2.0"
    settings.langsmith_tracing = False
    settings.redis_enabled = True
    settings.redis_required = False
    settings.pageindex_enabled = True
    settings.pageindex_selector_mode = "deterministic"
    settings.milvus_enabled = True
    settings.deepseek_mock_only = True
    settings.pageindex_cache_dir = tmp_path / "pageindex_cache"
    settings.data_dir = tmp_path / "runtime"
    settings.knowledge_dir = tmp_path / "knowledge"
    settings.pageindex_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.knowledge_dir.mkdir(parents=True, exist_ok=True)

    deepseek_provider = StaticDeepSeekProvider(
        outputs={
            "output_a": {
                "dialog_state": {"stage": "exploration"},
                "response": {
                    "reply_text": "听起来你最近承受了不少压力，我们先一起梳理一下。",
                    "reply_type": "empathy_plus_probe",
                    "follow_up_question": "最近哪件事最让你放不下？",
                    "tts_style": {"emotion": "warm"},
                    "avatar_action": {"preset": "gentle_listen"},
                },
                "safety": {},
            },
            "output_b": {
                "reassessment_result": {"goal_achievement": "partial"},
                "state_record": {
                    "current_psych_state": {
                        "emotion": {"dominant": "anxiety"},
                        "interaction": {"engagement": 0.8},
                    },
                    "store_as_next_turn_baseline": True,
                },
                "memory_update": {
                    "short_term_summary": "用户表达了睡眠和压力困扰。",
                    "facts_to_store": [{"key": "sleep_problem", "value": True, "confidence": 0.9}],
                },
                "profile_update": {"preferred_style": "supportive_gentle"},
                "dialog_state_update": {
                    "stage": "exploration",
                    "substage": "stress_probe",
                    "rapport_level": 0.5,
                    "user_engagement": 0.8,
                    "need_follow_up": True,
                    "last_intervention_type": "supportive_exploration",
                },
                "next_turn_plan": {"expected_goal": "继续温和探查"},
                "risk_event": {},
                "escalation_advice": {},
                "hotline_hint": {},
            },
            "pageindex_nodes": ["0001"],
        }
    )
    redis_client = fakeredis.FakeRedis(decode_responses=True)
    milvus_backend = InMemoryMilvusBackend()
    return build_container(
        settings=settings,
        redis_client=redis_client,
        deepseek_provider=deepseek_provider,
        milvus_backend=milvus_backend,
    )
