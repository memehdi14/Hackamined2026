"""
Pydantic models for the Manuscript-to-Video pipeline.

Pipeline stages (with HITL at every gate):
  PENDING  →  sections  →  summaries  →  scenes  →  visuals  →  complete

Each stage has:
  • AI-generated items that the user can review, edit, merge, split, or reorder
  • An 'approved' flag per item (individual) and a stage gate flag (global)
  • A 'locked' flag once finalized so re-running is a deliberate action
"""
from __future__ import annotations
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
import uuid
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Stage 1 — Sections
# ---------------------------------------------------------------------------

class ManuscriptSection(BaseModel):
    section_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order: int
    title: str
    content: str           # verbatim text extracted from manuscript
    word_count: int = 0
    # HITL controls
    approved: bool = False
    user_edited: bool = False   # True if user changed AI's version
    notes: str = ""             # optional annotation by user


# ---------------------------------------------------------------------------
# Stage 2 — Summaries
# ---------------------------------------------------------------------------

class SectionSummary(BaseModel):
    summary_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    section_id: str
    section_title: str
    summary: str            # 2–4 sentence condensed narrative
    key_points: List[str] = Field(default_factory=list)   # bullet points for overlays
    suggested_duration: float = 10.0   # seconds this scene should run
    tone: Literal["technical", "conversational", "formal", "beginner"] = "conversational"
    depth: Literal["expert", "intermediate", "beginner"] = "intermediate"
    # HITL controls
    approved: bool = False
    user_edited: bool = False
    notes: str = ""


# ---------------------------------------------------------------------------
# Stage 3 — Scene blueprints
# ---------------------------------------------------------------------------

class SceneBlueprint(BaseModel):
    blueprint_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    section_id: str
    scene_title: str
    narration_script: str   # full voiceover text
    on_screen_text: List[str] = Field(default_factory=list)  # key titles / bullets
    visual_approach: Literal["images", "direct_video"] = "images"
    duration: float = 10.0
    transition_in: Literal["cut", "fade", "dissolve", "wipe_left", "wipe_right"] = "fade"
    transition_out: Literal["cut", "fade", "dissolve", "wipe_left", "wipe_right"] = "fade"
    # HITL controls
    approved: bool = False
    user_edited: bool = False
    notes: str = ""


# ---------------------------------------------------------------------------
# Stage 4 — Visual assets (images or video) per scene
# ---------------------------------------------------------------------------

class ImageAsset(BaseModel):
    asset_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    prompt: str                          # DALL-E / Stable Diffusion prompt
    file_path: Optional[str] = None      # set once generated
    status: Literal["pending", "generating", "ready", "failed"] = "pending"
    display_duration: float = 3.0        # seconds this image appears in the slideshow
    order: int = 0
    # HITL: user can swap prompt, regenerate, or upload their own image
    user_overridden: bool = False
    custom_file_path: Optional[str] = None  # set if user uploads their own


class VideoAsset(BaseModel):
    asset_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    prompt: str                          # text-to-video prompt
    file_path: Optional[str] = None      # set once generated
    status: Literal["pending", "generating", "ready", "failed"] = "pending"
    user_overridden: bool = False
    custom_file_path: Optional[str] = None


class SceneVisuals(BaseModel):
    visuals_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    blueprint_id: str
    section_id: str
    visual_approach: Literal["images", "direct_video"] = "images"
    image_assets: List[ImageAsset] = Field(default_factory=list)
    video_asset: Optional[VideoAsset] = None
    # HITL controls
    approach_locked: bool = False   # True once user finalises approach choice
    approved: bool = False
    notes: str = ""


# ---------------------------------------------------------------------------
# Top-level pipeline state
# ---------------------------------------------------------------------------

PipelineStatus = Literal[
    "pending",       # just created
    "sections",      # AI produced sections; awaiting user review
    "summaries",     # AI produced summaries; awaiting user review
    "scenes",        # AI produced scene blueprints; awaiting user review
    "visuals",       # AI produced visual strategies; awaiting user review
    "generating",    # assets are being generated (images / video)
    "fast-tracking", # fast-track in progress (all stages running in background)
    "finalizing",    # building the actual timeline.json
    "complete",      # timeline built; pipeline done
    "error"          # something failed
]


class ManuscriptPipeline(BaseModel):
    pipeline_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    manuscript_text: str
    status: PipelineStatus = "pending"
    error_message: Optional[str] = None

    # Stage data
    sections: List[ManuscriptSection] = Field(default_factory=list)
    summaries: List[SectionSummary] = Field(default_factory=list)
    blueprints: List[SceneBlueprint] = Field(default_factory=list)
    scene_visuals: List[SceneVisuals] = Field(default_factory=list)

    # Stage gate approvals (True = user confirmed stage output, advance possible)
    sections_approved: bool = False
    summaries_approved: bool = False
    blueprints_approved: bool = False
    visuals_approved: bool = False

    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
