"""Strict LLM output schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class OutputAResponseModel(BaseModel):
    reply_text: str
    reply_type: str
    follow_up_question: str
    tts_style: dict[str, Any] = Field(default_factory=dict)
    avatar_action: dict[str, Any] = Field(default_factory=dict)


class OutputAModel(BaseModel):
    dialog_state: dict[str, Any] = Field(default_factory=dict)
    response: OutputAResponseModel
    safety: dict[str, Any] = Field(default_factory=dict)


class MemoryFactModel(BaseModel):
    type: str | None = None
    key: str
    value: Any
    confidence: float | None = None


class MemoryUpdateModel(BaseModel):
    short_term_summary: str
    facts_to_store: list[MemoryFactModel] = Field(default_factory=list)


class StateRecordModel(BaseModel):
    current_psych_state: dict[str, Any]
    store_as_next_turn_baseline: bool = True


class OutputBModel(BaseModel):
    reassessment_result: dict[str, Any] = Field(default_factory=dict)
    state_record: StateRecordModel
    memory_update: MemoryUpdateModel
    profile_update: dict[str, Any] = Field(default_factory=dict)
    dialog_state_update: dict[str, Any]
    next_turn_plan: dict[str, Any] = Field(default_factory=dict)
    risk_event: dict[str, Any] = Field(default_factory=dict)
    escalation_advice: dict[str, Any] = Field(default_factory=dict)
    hotline_hint: dict[str, Any] = Field(default_factory=dict)
