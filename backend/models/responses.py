"""
Pydantic models for API responses.
"""
from __future__ import annotations
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class ProjectCreateResponse(BaseModel):
    project_id: str
    project_name: str
    source_file_path: str


class ProjectGetResponse(BaseModel):
    project_id: str
    metadata: dict
    timeline_summary: dict


class IntentResponse(BaseModel):
    """Returned by POST /api/intent — either a command batch or a clarification question."""
    is_ambiguous: bool = False
    clarification_question: Optional[str] = None
    command_batch: Optional[dict] = None
    intent: Optional[dict] = None


class TimelineApplyResponse(BaseModel):
    success: bool
    new_version: int
    affected_scene_ids: List[str] = Field(default_factory=list)
    preview_invalidated: bool = True
    error: Optional[str] = None


class PreviewStatusResponse(BaseModel):
    task_id: str
    status: str  # queued | processing | complete | error
    progress_percent: int = 0
    preview_url: Optional[str] = None
    error_message: Optional[str] = None


class RenderStatusResponse(BaseModel):
    task_id: str
    status: str  # queued | processing | complete | error
    progress_percent: int = 0
    export_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    error_message: Optional[str] = None
