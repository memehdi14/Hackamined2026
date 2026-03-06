"""
Manuscript Pipeline Service
Persists and loads ManuscriptPipeline state.
Handles the final step: converting approved pipeline → timeline.json.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import settings
from models.manuscript import (
    ManuscriptPipeline,
    ManuscriptSection,
    SectionSummary,
    SceneBlueprint,
    SceneVisuals,
)
from models.timeline import (
    Timeline, Scene, TextOverlay, ImageOverlay, AudioTrack,
    TransitionObject, SceneTransitions, TextStyle, Position, Size,
)
from services.timeline_service import save_timeline


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------

def _pipeline_path(project_id: str) -> Path:
    return settings.PROJECTS_DIR / project_id / "manuscript_pipeline.json"


def save_pipeline(project_id: str, pipeline: ManuscriptPipeline) -> None:
    path = _pipeline_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    pipeline.updated_at = datetime.now(timezone.utc).isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pipeline.model_dump(), f, indent=2, default=str)


def load_pipeline(project_id: str) -> ManuscriptPipeline:
    path = _pipeline_path(project_id)
    if not path.exists():
        raise FileNotFoundError(f"No pipeline found for project: {project_id}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return ManuscriptPipeline.model_validate(data)


def pipeline_exists(project_id: str) -> bool:
    return _pipeline_path(project_id).exists()


# ---------------------------------------------------------------------------
# Timeline finalization
# Converts the fully approved pipeline into a Timeline and saves it,
# making it ready for the standard video editor.
# ---------------------------------------------------------------------------

def finalize_pipeline_to_timeline(
    project_id: str,
    pipeline: ManuscriptPipeline,
    project_name: str,
) -> Timeline:
    """
    Build a Timeline from the approved manuscript pipeline and persist it.
    Called after all 4 stages are approved.
    Returns the new Timeline so the router can redirect the user to the editor.
    """
    # Index by section / blueprint ids for O(1) lookups
    bp_by_section: dict[str, SceneBlueprint] = {
        bp.section_id: bp for bp in pipeline.blueprints if bp.approved
    }
    visuals_by_blueprint: dict[str, SceneVisuals] = {
        sv.blueprint_id: sv for sv in pipeline.scene_visuals if sv.approved
    }
    summary_by_section: dict[str, SectionSummary] = {
        s.section_id: s for s in pipeline.summaries
    }

    scenes: list[Scene] = []
    cursor: float = 0.0

    for section in sorted(pipeline.sections, key=lambda x: x.order):
        if not section.approved:
            continue
        bp = bp_by_section.get(section.section_id)
        if bp is None:
            continue
        sv = visuals_by_blueprint.get(bp.blueprint_id)

        duration = bp.duration
        scene_end = cursor + duration

        # --- Text overlays from on-screen text ---
        text_overlays: list[TextOverlay] = []
        n_texts = len(bp.on_screen_text)
        for idx, line in enumerate(bp.on_screen_text):
            slot = duration / max(n_texts, 1)
            text_overlays.append(
                TextOverlay(
                    content=line,
                    start_time=cursor + idx * slot,
                    end_time=cursor + (idx + 1) * slot,
                    position=Position(x=0.5, y=0.85),
                    style=TextStyle(font_size=40, bold=True, color="#FFFFFF"),
                    animation="fade_in",
                    source_reference="manuscript_pipeline",
                )
            )

        # --- Image overlays (images approach) ---
        image_overlays: list[ImageOverlay] = []
        if sv and sv.visual_approach == "images":
            img_cursor = cursor
            for asset in sorted(sv.image_assets, key=lambda a: a.order):
                fp = asset.custom_file_path or asset.file_path or ""
                if fp:
                    image_overlays.append(
                        ImageOverlay(
                            file_path=fp,
                            start_time=img_cursor,
                            end_time=img_cursor + asset.display_duration,
                            position=Position(x=0.5, y=0.5),
                            size=Size(width=1.0, height=1.0),
                            opacity=1.0,
                            source_reference="manuscript_pipeline",
                        )
                    )
                img_cursor += asset.display_duration

        # --- Build Scene ---
        summary = summary_by_section.get(section.section_id)
        tone = summary.tone if summary else "conversational"
        depth = summary.depth if summary else "intermediate"

        scene = Scene(
            scene_index=len(scenes),
            label=bp.scene_title,
            status="draft",
            start_time=cursor,
            end_time=scene_end,
            duration=duration,
            source_reference=f"manuscript_section:{section.section_id}",
            text_overlays=text_overlays,
            image_overlays=image_overlays,
            narration_script=bp.narration_script,
            visual_type=(
                "image" if (sv and sv.visual_approach == "images") else "video_clip"
            ),
            tone=tone,        # type: ignore[arg-type]
            depth_level=depth,  # type: ignore[arg-type]
            transitions=SceneTransitions(
                in_transition=TransitionObject(transition_type=bp.transition_in),
                out_transition=TransitionObject(transition_type=bp.transition_out),
            ),
        )
        scenes.append(scene)
        cursor = scene_end

    timeline = Timeline(
        project_name=project_name,
        source_document=pipeline.manuscript_text[:200] + "…",
        total_duration=cursor,
        scenes=scenes,
    )
    save_timeline(project_id, timeline)
    return timeline
