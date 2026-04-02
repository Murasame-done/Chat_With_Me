import os
from uuid import uuid4

import pytest

from backend.app.dependencies import build_container
from backend.app.main import create_app
from tests.live_support import drop_collections, ensure_langsmith_project, make_live_settings, purge_redis


@pytest.mark.e2e
@pytest.mark.skipif(
    os.getenv("RUN_E2E") != "1",
    reason="Set RUN_E2E=1 to execute live end-to-end tests.",
)
def test_live_e2e_contract(tmp_path):
    live_settings = make_live_settings(tmp_path / f"live_e2e_{uuid4().hex[:8]}", suffix=uuid4().hex[:8])
    ensure_langsmith_project(live_settings)
    purge_redis(live_settings)
    drop_collections(live_settings)
    try:
        container = build_container(settings=live_settings)
        app = create_app(container=container)
        from fastapi.testclient import TestClient

        client = TestClient(app)
        user_id = "u_live_e2e"

        source_dir = tmp_path / "knowledge"
        source_dir.mkdir(parents=True, exist_ok=True)
        (source_dir / "sleep.md").write_text(
            "# 睡眠卫生\n保持规律作息，减轻压力。\n# 放松训练\n睡前进行呼吸放松。",
            encoding="utf-8",
        )

        live_resp = client.get("/api/v1/health/live")
        assert live_resp.status_code == 200
        assert live_resp.json()["payload"]["status"] == "alive"

        create_resp = client.post(
            "/api/v1/knowledge/bases",
            json={
                "schema_version": "2.0",
                "meta": {"source": "e2e"},
                "payload": {
                    "name": "Live E2E Manual",
                    "route": "hybrid",
                    "knowledge_type": "manual",
                    "namespace": "default",
                    "tags": ["e2e"],
                },
                "extensions": {},
            },
        )
        assert create_resp.status_code == 200
        base_id = create_resp.json()["payload"]["base_id"]

        import_resp = client.post(
            "/api/v1/knowledge/import-jobs",
            json={
                "schema_version": "2.0",
                "meta": {"source": "e2e"},
                "payload": {
                    "base_id": base_id,
                    "source_dir": str(source_dir),
                    "files": [],
                    "inline": True,
                },
                "extensions": {},
            },
        )
        assert import_resp.status_code == 200
        assert import_resp.json()["payload"]["status"] == "completed"

        query_resp = client.post(
            "/api/v1/knowledge/query",
            json={
                "schema_version": "2.0",
                "meta": {"source": "e2e"},
                "payload": {
                    "query": "睡眠 压力",
                    "options": {
                        "mode": "auto",
                        "knowledge_type": "manual",
                        "document_scope": "long_doc",
                        "filters": {"base_id": base_id},
                    },
                    "debug": {"trace": True},
                },
                "extensions": {},
            },
        )
        assert query_resp.status_code == 200
        query_payload = query_resp.json()["payload"]
        assert query_payload["route_used"] == "hybrid"
        assert query_payload["retrieval_context"]["pageindex_hits"]
        assert query_payload["retrieval_context"]["knowledge_hits"]

        session_resp = client.post(
            "/api/v1/sessions",
            json={
                "schema_version": "2.0",
                "meta": {"user_id": user_id, "source": "e2e"},
                "payload": {"user_id": user_id, "avatar_id": "elder_female_01", "profile_seed": {"user_id": user_id}},
                "extensions": {},
            },
        )
        assert session_resp.status_code == 200
        session_id = session_resp.json()["payload"]["session_id"]

        turn_resp = client.post(
            f"/api/v1/sessions/{session_id}/turns",
            json={
                "schema_version": "2.0",
                "meta": {"user_id": user_id, "source": "e2e"},
                "payload": {
                    "input_type": "text",
                    "text_input": "我最近睡不着，压力很大",
                    "client_state": {"mic_on": True},
                },
                "extensions": {},
            },
        )
        assert turn_resp.status_code == 200
        turn_payload = turn_resp.json()["payload"]
        assert turn_payload["output_a"]["response"]["reply_text"]
        assert turn_payload["output_b"]["dialog_state_update"]["stage"]

        ready_resp = client.get("/api/v1/health/ready")
        assert ready_resp.status_code == 200
        assert ready_resp.json()["payload"]["status"] == "ready"

        restarted = build_container(settings=live_settings)
        assert restarted.memory_store.get_session(session_id) is not None
        assert restarted.redis_store.xrange_json(f"memory:event:{user_id}")
    finally:
        purge_redis(live_settings)
        drop_collections(live_settings)
