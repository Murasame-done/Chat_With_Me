from __future__ import annotations

import copy
import os
import time
from uuid import uuid4

import pytest
from langsmith import Client as LangSmithClient
from langsmith.run_trees import get_cached_client
from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections, db, utility

from backend.app.dependencies import build_container
from backend.app.services.exceptions import MilvusServiceError
from backend.app.services.real_milvus_backend import RealMilvusBackend
from backend.app.services.redis_store import RedisStateStore
from backend.app.services.telemetry import tracing_scope


pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.getenv("RUN_LIVE") != "1", reason="Set RUN_LIVE=1 to execute live infrastructure tests."),
]


def _graph_input(text: str) -> dict:
    return {
        "previous_context": {
            "dialog_state": {"stage": "exploration", "rapport_level": 0.5},
            "user_profile": {},
            "memory_context": {},
            "long_term_context": {},
            "baseline_state": {},
        },
        "perception_result": {"text_observation": {"merged_text": text}},
        "current_psych_state": {
            "emotion": {"dominant": "anxiety"},
            "interaction": {"engagement": 0.8},
            "confidence": 0.8,
        },
        "retrieval_context": {"route_used": "hybrid", "pageindex_hits": [], "knowledge_hits": [], "memory_hits": []},
    }


def _wait_for_run(client: LangSmithClient, project_name: str, marker: str, *, timeout_s: float = 30.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        runs = list(client.list_runs(project_name=project_name, limit=20))
        for run in runs:
            metadata = (((getattr(run, "extra", None) or {}).get("metadata")) or {})
            if metadata.get("live_test") == marker:
                return run
        time.sleep(2)
    return None


def test_live_redis_persistence_survives_container_restart(live_settings, live_container):
    suffix = uuid4().hex[:8]
    session_id = f"sess_live_{suffix}"
    user_id = f"user_live_{suffix}"
    live_container.memory_store.create_session(session_id, {"profile_seed": {"user_id": user_id}, "avatar_id": None})
    live_container.memory_store.save_turn(
        session_id,
        dialog_state={"stage": "exploration"},
        baseline_state={"emotion": {"dominant": "anxiety"}},
        short_term_summary="用户表达了睡眠与压力问题。",
        output_a={"response": {"reply_text": "我们先一起看看睡眠问题。"}},
    )
    live_container.milvus.apply_output_b(
        user_id,
        {
            "memory_update": {
                "short_term_summary": "用户表达了睡眠与压力问题。",
                "facts_to_store": [{"key": "sleep_problem", "value": True, "confidence": 0.95}],
            },
            "profile_update": {"preferred_style": "supportive_gentle"},
            "risk_event": {},
        },
        session_id=session_id,
        turn_id=f"turn_{suffix}",
    )

    restarted = build_container(settings=live_settings)
    session = restarted.memory_store.get_session(session_id)
    assert session is not None
    assert session["recent_summaries"][-1] == "用户表达了睡眠与压力问题。"
    context = restarted.milvus.load_context(user_id)
    assert context["user_profile"]["preferred_style"] == "supportive_gentle"

    result = restarted.retrieval_orchestrator.query(
        query="sleep_problem",
        mode="auto",
        knowledge_type="memory",
        filters={"user_id": user_id, "memory_type": "episodic_memory"},
    )
    assert result["memory_hits"]


def test_live_milvus_schema_drift_is_detected(live_settings):
    drift_settings = copy.deepcopy(live_settings)
    suffix = uuid4().hex[:8]
    drift_settings.redis_key_prefix = f"{live_settings.redis_key_prefix}_drift_{suffix}"
    drift_settings.milvus_section_collection = f"dh_sections_drift_{suffix}"
    drift_settings.milvus_chunk_collection = f"dh_chunks_drift_{suffix}"
    drift_settings.milvus_memory_collection = f"dh_memory_drift_{suffix}"

    alias = f"drift_{suffix}"
    bootstrap_alias = f"{alias}_bootstrap"
    connections.connect(alias=bootstrap_alias, host=drift_settings.milvus_host, port=drift_settings.milvus_port, secure=drift_settings.milvus_secure)
    if drift_settings.milvus_database not in db.list_database(using=bootstrap_alias):
        db.create_database(drift_settings.milvus_database, using=bootstrap_alias)
    connections.connect(
        alias=alias,
        host=drift_settings.milvus_host,
        port=drift_settings.milvus_port,
        secure=drift_settings.milvus_secure,
        db_name=drift_settings.milvus_database,
    )
    db.using_database(drift_settings.milvus_database, using=alias)
    if utility.has_collection(drift_settings.milvus_section_collection, using=alias):
        utility.drop_collection(drift_settings.milvus_section_collection, using=alias)

    schema = CollectionSchema(
        fields=[
            FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=256, is_primary=True),
            FieldSchema(name="dense_vec", dtype=DataType.FLOAT_VECTOR, dim=drift_settings.embedding_dimension - 1),
        ],
        description="Intentionally drifted schema for live test.",
        enable_dynamic_field=False,
    )
    Collection(name=drift_settings.milvus_section_collection, schema=schema, using=alias)
    try:
        with pytest.raises(MilvusServiceError) as excinfo:
            RealMilvusBackend(drift_settings, redis_store=RedisStateStore(drift_settings))
        assert excinfo.value.code == "MILVUS_SCHEMA_MISMATCH"
    finally:
        if utility.has_collection(drift_settings.milvus_section_collection, using=alias):
            utility.drop_collection(drift_settings.milvus_section_collection, using=alias)


def test_live_deepseek_network_call_returns_valid_output_a(live_container):
    output = live_container.deepseek_client.generate_output_a(_graph_input("我最近睡不着，压力很大"))
    assert output["response"]["reply_text"]
    assert output["response"]["reply_type"]
    assert live_container.health_registry.snapshot()["deepseek"]["status"] == "ready"


def test_live_langsmith_reports_trace(live_container, live_settings):
    marker = uuid4().hex[:8]
    with tracing_scope(
        enabled=True,
        project_name=live_settings.langsmith_project,
        metadata={"live_test": marker, "case": "langsmith_trace"},
        tags=["live", "deepseek"],
    ):
        live_container.deepseek_client.generate_output_a(_graph_input("我最近睡不着，压力很大"))
    get_cached_client().flush()

    client = LangSmithClient(api_url=live_settings.langsmith_endpoint, api_key=live_settings.langsmith_api_key)
    run = _wait_for_run(client, live_settings.langsmith_project, marker)
    assert run is not None
    assert run.name == "deepseek_output"
    assert "live" in (run.tags or [])


def test_live_pageindex_llm_selector_uses_deepseek(live_container):
    base = live_container.retrieval_orchestrator.create_base(
        name=f"PageIndex Live {uuid4().hex[:6]}",
        description=None,
        namespace="default",
        route="hybrid",
        knowledge_type="manual",
        tags=["live"],
    )
    live_container.retrieval_orchestrator.ingest_documents(
        base.base_id,
        [
            {
                "title": "睡眠指南",
                "content": "# 睡眠卫生\n保持规律作息，缓解压力。\n# 运动\n适度运动有助于改善睡眠。\n# 饮食\n减少晚间刺激性饮料。",
                "metadata": {"source": "live_pageindex"},
            }
        ],
    )
    result = live_container.retrieval_orchestrator.query(
        query="睡眠 压力",
        mode="auto",
        knowledge_type="manual",
        document_scope="long_doc",
        filters={"base_id": base.base_id},
        debug_trace=True,
    )
    assert result["route_used"] == "hybrid"
    assert result["pageindex_hits"]
    assert result["knowledge_hits"]
    assert any(node["selected_by_llm"] for node in result["trace"]["pageindex_selected_nodes"])
