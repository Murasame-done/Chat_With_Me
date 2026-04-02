from backend.app.graph.nodes import GraphDependencies, safety_node
from tests.support import build_test_container


def test_safety_node_rewrites_high_risk_output(tmp_path):
    container = build_test_container(tmp_path)
    settings = container.settings
    deps = GraphDependencies(
        settings=settings,
        memory_store=container.memory_store,
        retrieval_orchestrator=container.retrieval_orchestrator,
        deepseek_client=container.deepseek_client,
    )
    state = {
        "perception_result": {"text_observation": {"merged_text": "我不想活了"}},
        "current_psych_state": {"risk": {"crisis_risk": 0.95}},
        "output_a": {
            "dialog_state": {"stage": "exploration"},
            "response": {
                "reply_text": "原始回复",
                "reply_type": "probe",
                "follow_up_question": "原问题",
                "tts_style": {},
                "avatar_action": {},
            },
            "safety": {},
        },
        "output_b": {},
    }
    result = safety_node(state, deps)
    assert result["output_a"]["response"]["reply_type"] == "safety_support"
    assert result["output_b"]["risk_event"]["trigger"] in {"crisis_keyword", f"crisis_risk>={settings.risk_threshold}"}
