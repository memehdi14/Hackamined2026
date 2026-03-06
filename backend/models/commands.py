"""
Pydantic models for all Edit Commands.
Matches EDIT_COMMANDS.md exactly.
"""
from __future__ import annotations
from typing import Optional, Literal, List, Any
from pydantic import BaseModel, Field
import uuid


class EditCommand(BaseModel):
    command_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    command_type: str  # e.g. "delete_text", "add_text", "trim", etc.
    target_id: str
    target_type: Literal["scene", "clip", "text", "image", "audio", "effect"]
    parameters: dict = Field(default_factory=dict)
    source_reference: str = "user_instruction"
    confidence: float = 1.0
    generated_by: str = "command_planner_agent"
    requires_approval: bool = True


class CommandBatch(BaseModel):
    batch_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    commands: List[EditCommand] = Field(default_factory=list)
    description: str = ""
    requires_approval: bool = True
    confidence: float = 1.0
    source_reference: str = "user_instruction"
