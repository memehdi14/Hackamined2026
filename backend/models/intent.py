"""
Pydantic models for the Intent Object output by the Intent Agent.
"""
from __future__ import annotations
from typing import Optional, Literal
from pydantic import BaseModel, Field
import uuid


class TimeReference(BaseModel):
    start: Optional[float] = None
    end: Optional[float] = None


class IntentObject(BaseModel):
    intent_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action: Literal[
        "delete", "replace", "add", "trim", "style",
        "reorder", "set_tone", "set_depth", "add_effect",
        "add_filter", "replace_audio", "update_narration",
        "add_scene", "delete_scene", "replace_element"
    ]
    target_type: Literal["text", "image", "audio", "clip", "scene", "effect", "transition"]
    time_reference: TimeReference = Field(default_factory=TimeReference)
    target_hint: str = ""
    additional_params: dict = Field(default_factory=dict)
    is_ambiguous: bool = False
    clarification_question: Optional[str] = None
    confidence: float = 1.0
    source_reference: str = "user_instruction"
