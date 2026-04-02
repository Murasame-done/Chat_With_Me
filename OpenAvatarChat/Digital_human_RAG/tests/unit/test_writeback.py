from backend.app.graph.nodes import GraphDependencies, writeback_node
from tests.support import build_test_container


def test_writeback_updates_memory_layers(tmp_path):
    container = build_test_container(tmp_path)
    memory_store = container.memory_store
    memory_store.create_session("sess_1", {"profile_seed": {}, "avatar_id": None})
    deps = GraphDependencies(
        settings=container.settings,
        memory_store=memory_store,
        retrieval_orchestrator=container.retrieval_orchestrator,
        deepseek_client=container.deepseek_client,
    )
    state = {
        "meta": {"session_id": "sess_1", "user_id": "u001", "turn_id": "turn_1"},
        "output_a": {"response": {"reply_text": "hello"}},
        "output_b": {
            "dialog_state_update": {"stage": "exploration"},
            "state_record": {"current_psych_state": {"emotion": {"dominant": "anxiety"}}},
            "memory_update": {
                "short_term_summary": "summary",
                "facts_to_store": [{"key": "stress", "value": "high"}],
            },
            "profile_update": {"preferred_style": "supportive_gentle"},
        },
    }
    writeback_node(state, deps)
    session = memory_store.get_session("sess_1")
    assert session["recent_summaries"][-1] == "summary"
    assert container.redis_store.xrange_json("memory:event:u001")
