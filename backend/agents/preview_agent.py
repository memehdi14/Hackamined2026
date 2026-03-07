"""
Preview Agent — generates low-resolution preview videos.
Uses MoviePy + FFmpeg. No LLM.
"""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from config import settings
from models.timeline import Timeline
from services.timeline_service import load_timeline
from services.render_service import (
    build_base_clip, apply_effects, apply_text_overlays,
    apply_image_overlays, apply_scene_audio, apply_global_audio,
    add_watermark, concatenate_with_transitions,
)

# In-memory task store (replace with Redis for production)
_tasks: dict = {}


def create_preview_task(project_id: str, scene_ids: List[str], full_preview: bool) -> str:
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {
        "task_id": task_id,
        "status": "queued",
        "progress_percent": 0,
        "preview_url": None,
        "error_message": None,
        "project_id": project_id,
        "scene_ids": scene_ids,
        "full_preview": full_preview,
    }
    return task_id


def get_preview_status(task_id: str) -> dict:
    return _tasks.get(task_id, {"task_id": task_id, "status": "not_found"})


async def run_preview(task_id: str) -> None:
    """Actually run the preview render (called as background task)."""
    task = _tasks.get(task_id)
    if not task:
        return

    _tasks[task_id]["status"] = "processing"
    project_id = task["project_id"]
    scene_ids = task["scene_ids"]
    full_preview = task["full_preview"]

    scene_clips = []
    final = None
    try:
        timeline = load_timeline(project_id)
        version = timeline.version

        # Determine which scenes to render
        if full_preview or not scene_ids:
            scenes = sorted(timeline.scenes, key=lambda s: s.scene_index)
            suffix = "full"
        else:
            scenes = [s for s in timeline.scenes if s.scene_id in scene_ids]
            suffix = scene_ids[0] if len(scene_ids) == 1 else "multi"

        resolution = (settings.PREVIEW_WIDTH, settings.PREVIEW_HEIGHT)

        total = len(scenes)
        for i, scene in enumerate(scenes):
            clip = build_base_clip(scene, resolution)
            clip = apply_effects(clip, scene.effects)
            clip = apply_text_overlays(clip, scene.text_overlays, settings.PREVIEW_FPS)
            clip = apply_image_overlays(clip, scene.image_overlays)
            clip = apply_scene_audio(clip, scene)
            scene_clips.append(clip)
            _tasks[task_id]["progress_percent"] = int((i + 1) / total * 80)

        final = concatenate_with_transitions(scene_clips, scenes)
        final = apply_global_audio(final, timeline.global_audio)
        final = add_watermark(final, "PREVIEW")

        # Resize to preview resolution
        final = final.resized(resolution)

        out_dir = settings.PREVIEWS_DIR / project_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"preview_v{version}_{suffix}.mp4"

        final.write_videofile(
            str(out_path),
            fps=settings.PREVIEW_FPS,
            codec="libx264",
            audio_codec="aac",
            bitrate="1500k",
            logger=None,
            verbose=False,
        )

        _tasks[task_id]["status"] = "complete"
        _tasks[task_id]["progress_percent"] = 100
        _tasks[task_id]["preview_url"] = f"/previews/{project_id}/preview_v{version}_{suffix}.mp4"
        _tasks[task_id]["rendered_at"] = datetime.now(timezone.utc).isoformat()

    except Exception as e:
        _tasks[task_id]["status"] = "error"
        _tasks[task_id]["error_message"] = str(e)
    finally:
        if final is not None:
            try:
                final.close()
            except Exception:
                pass
        for c in scene_clips:
            try:
                c.close()
            except Exception:
                pass
