"""DeepSeek client with strict schema validation and optional repair retry."""

from __future__ import annotations

import json
from typing import Any, Protocol

import httpx
from pydantic import ValidationError

from backend.app.config import Settings
from backend.app.graph.prompts import OUTPUT_A_PROMPT, OUTPUT_B_PROMPT, SYSTEM_PROMPT_CORE
from backend.app.schemas.llm import OutputAModel, OutputBModel
from backend.app.services.exceptions import DeepSeekServiceError
from backend.app.services.health_registry import HealthRegistry
from backend.app.services.telemetry import maybe_traceable


class DeepSeekProvider(Protocol):
    def complete(self, *, settings: Settings, payload: dict[str, Any]) -> str: ...


class HttpDeepSeekProvider:
    def __init__(self, health_registry: HealthRegistry | None = None) -> None:
        self.health_registry = health_registry

    def complete(self, *, settings: Settings, payload: dict[str, Any]) -> str:
        if not settings.deepseek_api_key:
            raise DeepSeekServiceError(
                code="DEEPSEEK_AUTH",
                message="DeepSeek API key is not configured.",
                status_code=503,
            )
        try:
            with httpx.Client(
                base_url=settings.deepseek_base_url.rstrip("/"),
                timeout=settings.deepseek_timeout_s,
            ) as client:
                response = client.post(
                    "/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.deepseek_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
            if response.status_code in {401, 403}:
                raise DeepSeekServiceError(
                    code="DEEPSEEK_AUTH",
                    message="DeepSeek rejected the API credentials.",
                    status_code=502,
                    details={"status_code": response.status_code},
                )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            if self.health_registry:
                self.health_registry.mark_success(
                    "deepseek",
                    details={"model": settings.deepseek_model, "base_url": settings.deepseek_base_url},
                )
            return content
        except httpx.TimeoutException as exc:
            raise DeepSeekServiceError(
                code="DEEPSEEK_TIMEOUT",
                message="DeepSeek request timed out.",
                status_code=504,
                details={"reason": str(exc)},
            ) from exc
        except DeepSeekServiceError:
            raise
        except Exception as exc:
            if self.health_registry:
                self.health_registry.mark_failure(
                    "deepseek",
                    error_code="REQUEST_FAILED",
                    details={"reason": str(exc)},
                    configured=True,
                )
            raise DeepSeekServiceError(
                code="DEEPSEEK_REQUEST_FAILED",
                message="DeepSeek request failed.",
                status_code=502,
                details={"reason": str(exc)},
            ) from exc


class StaticDeepSeekProvider:
    def __init__(self, outputs: dict[str, dict[str, Any]]) -> None:
        self.outputs = outputs

    def complete(self, *, settings: Settings, payload: dict[str, Any]) -> str:
        last_message = payload["messages"][-1]["content"]
        if "node_list" in last_message:
            return json.dumps({"thinking": "static", "node_list": self.outputs.get("pageindex_nodes", [])}, ensure_ascii=False)
        if "dialog_state" in last_message and "response" in last_message:
            return json.dumps(self.outputs["output_a"], ensure_ascii=False)
        return json.dumps(self.outputs["output_b"], ensure_ascii=False)


def _extract_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


class DeepSeekClient:
    def __init__(
        self,
        settings: Settings,
        *,
        provider: DeepSeekProvider | None = None,
        health_registry: HealthRegistry | None = None,
    ) -> None:
        self.settings = settings
        self.health_registry = health_registry
        self.provider = provider or HttpDeepSeekProvider(health_registry=health_registry)

    def _default_output_a(self, graph_input: dict[str, Any]) -> dict[str, Any]:
        psych_state = graph_input["current_psych_state"]
        dominant = psych_state["emotion"]["dominant"]
        merged_text = graph_input["perception_result"]["text_observation"]["merged_text"]
        reply = (
            "听起来你现在承受了不少压力，我会陪你一步一步说清楚。"
            if dominant == "anxiety"
            else "谢谢你愿意继续说下去，我们可以慢慢梳理你的感受。"
        )
        question = "最近哪件事最让你放不下？" if merged_text else "你现在最想先从哪件事说起？"
        return {
            "dialog_state": graph_input["previous_context"]["dialog_state"],
            "response": {
                "reply_text": f"{reply}{question}",
                "reply_type": "empathy_plus_probe",
                "follow_up_question": question,
                "tts_style": {"emotion": "warm", "speed": 0.95, "pause_level": "medium"},
                "avatar_action": {"preset": "gentle_listen", "intensity": 0.4},
            },
        }

    def _default_output_b(self, graph_input: dict[str, Any]) -> dict[str, Any]:
        current = graph_input["current_psych_state"]
        reassessment = graph_input["reassessment_result"]
        summary = graph_input["retrieval_context"]
        return {
            "reassessment_result": reassessment,
            "state_record": {
                "current_psych_state": current,
                "store_as_next_turn_baseline": True,
            },
            "memory_update": {
                "short_term_summary": "用户本轮表达了压力与情绪线索，系统建议继续温和探查。",
                "facts_to_store": [
                    {"type": "topic", "key": "dominant_emotion", "value": current["emotion"]["dominant"], "confidence": current["confidence"]},
                    {"type": "retrieval", "key": "route_used", "value": summary["route_used"], "confidence": 1.0},
                ],
            },
            "profile_update": {"preferred_style": "supportive_gentle", "communication_speed": "slow_medium"},
            "dialog_state_update": {
                "stage": "exploration",
                "substage": "stress_probe",
                "rapport_level": min(0.95, graph_input["previous_context"]["dialog_state"].get("rapport_level", 0.4) + 0.06),
                "user_engagement": current["interaction"]["engagement"],
                "need_follow_up": True,
                "last_intervention_type": "supportive_exploration",
            },
            "next_turn_plan": {
                "baseline_state": current,
                "expected_goal": "明确当前压力来源，并继续观察风险变化",
                "intervention_type": "supportive_exploration",
                "next_observation_focus": ["是否愿意展开诱因", "紧张程度是否缓和", "是否出现高风险线索"],
            },
            "risk_event": {},
            "escalation_advice": {},
            "hotline_hint": {},
        }

    def _completion_payload(self, *, instruction: str, graph_input: dict[str, Any]) -> dict[str, Any]:
        return {
            "model": self.settings.deepseek_model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT_CORE},
                {
                    "role": "user",
                    "content": (
                        f"{instruction}\n"
                        "Return only valid JSON.\n"
                        "Fill every required field and keep structure stable.\n"
                        f"Input:\n{json.dumps(graph_input, ensure_ascii=False)}"
                    ),
                },
            ],
        }

    def _repair_payload(self, *, broken_content: str, schema_name: str) -> dict[str, Any]:
        return {
            "model": self.settings.deepseek_model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Repair the broken JSON. Return only valid JSON."},
                {
                    "role": "user",
                    "content": (
                        f"Schema name: {schema_name}\n"
                        "The following content must be repaired into valid JSON that matches the schema.\n"
                        f"Broken content:\n{broken_content}"
                    ),
                },
            ],
        }

    def _validate_output(self, *, content: str, schema_name: str, model_type):
        try:
            parsed = _extract_json(content)
        except json.JSONDecodeError as exc:
            raise DeepSeekServiceError(
                code="DEEPSEEK_INVALID_JSON",
                message="DeepSeek did not return valid JSON.",
                status_code=502,
                details={"reason": str(exc), "schema": schema_name},
            ) from exc
        try:
            return model_type.model_validate(parsed)
        except ValidationError as exc:
            raise DeepSeekServiceError(
                code="DEEPSEEK_SCHEMA_INVALID",
                message="DeepSeek returned JSON that does not match the schema.",
                status_code=502,
                details={"schema": schema_name, "reason": exc.errors()},
            ) from exc

    @maybe_traceable(name="deepseek_output", run_type="llm")
    def _call_and_validate(self, *, payload: dict[str, Any], schema_name: str, model_type):
        raw_content = self.provider.complete(settings=self.settings, payload=payload)
        try:
            return self._validate_output(content=raw_content, schema_name=schema_name, model_type=model_type)
        except DeepSeekServiceError as first_error:
            repair_payload = self._repair_payload(broken_content=raw_content, schema_name=schema_name)
            repaired_content = self.provider.complete(settings=self.settings, payload=repair_payload)
            try:
                return self._validate_output(content=repaired_content, schema_name=schema_name, model_type=model_type)
            except DeepSeekServiceError:
                raise first_error

    def generate_output_a(self, graph_input: dict[str, Any]) -> dict[str, Any]:
        payload = self._completion_payload(
            instruction=(
                f"{OUTPUT_A_PROMPT}\n"
                'JSON schema: {"dialog_state": object, "response": {"reply_text": string, "reply_type": string, '
                '"follow_up_question": string, "tts_style": object, "avatar_action": object}, "safety": object}'
            ),
            graph_input=graph_input,
        )
        model = self._call_and_validate(payload=payload, schema_name="OutputA", model_type=OutputAModel)
        return model.model_dump()

    def generate_output_b(self, graph_input: dict[str, Any]) -> dict[str, Any]:
        payload = self._completion_payload(
            instruction=(
                f"{OUTPUT_B_PROMPT}\n"
                'JSON schema: {"reassessment_result": object, "state_record": object, "memory_update": object, '
                '"profile_update": object, "dialog_state_update": object, "next_turn_plan": object, '
                '"risk_event": object, "escalation_advice": object, "hotline_hint": object}'
            ),
            graph_input=graph_input,
        )
        model = self._call_and_validate(payload=payload, schema_name="OutputB", model_type=OutputBModel)
        return model.model_dump()

    def select_pageindex_nodes(self, query: str, candidate_nodes: list[dict[str, Any]]) -> list[str]:
        if not candidate_nodes:
            return []
        payload = {
            "model": self.settings.deepseek_model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Select relevant document nodes for retrieval. Return only JSON."},
                {
                    "role": "user",
                    "content": (
                        f"Query: {query}\n"
                        f"Candidate nodes: {json.dumps(candidate_nodes, ensure_ascii=False)}\n"
                        'Return {"thinking": string, "node_list": [node_id, ...]}.'
                    ),
                },
            ],
        }
        raw = self.provider.complete(settings=self.settings, payload=payload)
        parsed = _extract_json(raw)
        node_list = parsed.get("node_list", [])
        return [str(item) for item in node_list if str(item)]

    def rewrite_safety_output_a(self, output_a: dict[str, Any], *, reason: str) -> dict[str, Any]:
        safe_text = (
            "我注意到你刚才提到的内容可能涉及较高风险。"
            "如果你现在有伤害自己或他人的冲动，请立刻联系当地紧急热线、身边可信任的人，或尽快寻求专业帮助。"
            "如果你愿意，我也可以先陪你把最紧急的部分说清楚。"
        )
        rewritten = dict(output_a)
        rewritten["response"] = dict(output_a.get("response", {}))
        rewritten["response"]["reply_text"] = safe_text
        rewritten["response"]["reply_type"] = "safety_support"
        rewritten["response"]["follow_up_question"] = "你现在身边有没有可以立刻联系的人？"
        rewritten.setdefault("safety", {})["reason"] = reason
        return OutputAModel.model_validate(rewritten).model_dump()
