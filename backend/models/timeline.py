"""
Pydantic models for all timeline schemas.
Matches TIMELINE_STRUCTURE.md exactly.
"""
from __future__ import annotations
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
import uuid
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------

class Resolution(BaseModel):
    width: int = 1920
    height: int = 1080


class Position(BaseModel):
    x: float = 0.5  # 0.0–1.0 fraction of frame width
    y: float = 0.5  # 0.0–1.0 fraction of frame height


class Size(BaseModel):
    width: float = 0.8  # 0.0–1.0 fraction of frame width
    height: float = 0.6  # 0.0–1.0 fraction of frame height


class TextStyle(BaseModel):
    font_size: int = 48
    font_family: str = "Inter"
    color: str = "#FFFFFF"
    background_color: str = "transparent"
    background_padding: int = 16
    background_width_multiplier: float = 1.0
    background_max_width_ratio: float = 0.6
    background_opacity: float = 0.92
    background_min_width_ratio: float = 0.0
    background_min_height_ratio: float = 0.0
    bold: bool = True
    italic: bool = False
    alignment: Literal["left", "center", "right"] = "center"


class TransitionObject(BaseModel):
    transition_type: Literal["cut", "fade", "dissolve", "wipe_left", "wipe_right"] = "cut"
    duration: float = 0.5


class SceneTransitions(BaseModel):
    in_transition: Optional[TransitionObject] = Field(None, alias="in")
    out_transition: Optional[TransitionObject] = Field(None, alias="out")

    model_config = {"populate_by_name": True}


# ---------------------------------------------------------------------------
# Main element schemas
# ---------------------------------------------------------------------------

class Clip(BaseModel):
    clip_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_file: str
    source_start: float = 0.0
    source_end: float
    timeline_start: float = 0.0
    timeline_end: float
    volume: float = 0.8
    playback_rate: float = 1.0
    muted: bool = False


class TextOverlay(BaseModel):
    text_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    start_time: float
    end_time: float
    position: Position = Field(default_factory=Position)
    style: TextStyle = Field(default_factory=TextStyle)
    animation: Literal["none", "fade_in", "slide_in", "typewriter"] = "none"
    source_reference: str = "user_instruction"


class ImageOverlay(BaseModel):
    image_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    file_path: str
    start_time: float
    end_time: float
    position: Position = Field(default_factory=Position)
    size: Size = Field(default_factory=Size)
    opacity: float = 1.0
    source_reference: str = "user_instruction"


class AudioTrack(BaseModel):
    audio_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    file_path: str
    start_time: float = 0.0
    end_time: float
    volume: float = 0.8
    fade_in: float = 0.0
    fade_out: float = 0.0
    loop: bool = False
    audio_type: Literal["background_music", "voiceover", "sound_effect"] = "voiceover"


class EffectParameters(BaseModel):
    intensity: float = 0.5
    direction: Optional[str] = None
    from_value: Optional[float] = None
    to_value: Optional[float] = None


class Effect(BaseModel):
    effect_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    effect_type: Literal["zoom", "pan", "blur", "brightness", "contrast", "grayscale", "vignette", "sepia", "vintage", "warm", "cool"]
    start_time: float
    end_time: float
    parameters: EffectParameters = Field(default_factory=EffectParameters)


class DetectedElement(BaseModel):
    """Element detected in video frames via GPT-4o Vision (text, diagram, logo, object)."""
    element_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    element_type: Literal["text", "diagram", "logo", "object"] = "text"
    content: str = ""
    original_content: str = ""
    position: str = "center"  # approximate region description
    # Normalized bbox in frame coordinates (0..1), if available from vision.
    bbox_x: Optional[float] = None
    bbox_y: Optional[float] = None
    bbox_width: Optional[float] = None
    bbox_height: Optional[float] = None
    confidence: float = 0.8
    editable: bool = True
    suggestion: str = ""
    replaced: bool = False
    replacement_overlay_id: Optional[str] = None  # text_id or image_id of replacement


class SceneVersion(BaseModel):
    version: int
    timestamp: str
    snapshot: dict


class Scene(BaseModel):
    scene_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    scene_index: int = 0
    label: str = "Untitled Scene"
    status: Literal["ready", "draft", "error"] = "draft"
    start_time: float = 0.0
    end_time: float = 10.0
    duration: float = 10.0
    source_reference: str = ""
    clips: List[Clip] = Field(default_factory=list)
    text_overlays: List[TextOverlay] = Field(default_factory=list)
    image_overlays: List[ImageOverlay] = Field(default_factory=list)
    effects: List[Effect] = Field(default_factory=list)
    transitions: SceneTransitions = Field(default_factory=SceneTransitions)
    audio_tracks: List[AudioTrack] = Field(default_factory=list)
    detected_elements: List[DetectedElement] = Field(default_factory=list)
    narration_script: str = ""
    visual_type: Literal["text", "image", "chart", "animation", "video_clip"] = "text"
    tone: Literal["technical", "conversational", "formal", "beginner"] = "conversational"
    depth_level: Literal["expert", "intermediate", "beginner"] = "intermediate"
    confidence: float = 1.0
    version_history: List[SceneVersion] = Field(default_factory=list)


class TimelineVersion(BaseModel):
    version: int
    timestamp: str
    changed_by: str
    commands_applied: List[dict] = Field(default_factory=list)
    snapshot: dict = Field(default_factory=dict)


class Timeline(BaseModel):
    timeline_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_name: str = "Untitled Project"
    source_document: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    version: int = 1
    total_duration: float = 0.0
    resolution: Resolution = Field(default_factory=Resolution)
    fps: int = 30
    scenes: List[Scene] = Field(default_factory=list)
    global_audio: List[AudioTrack] = Field(default_factory=list)
    timeline_history: List[TimelineVersion] = Field(default_factory=list)
