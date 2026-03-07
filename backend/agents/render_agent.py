"""
Render Agent — full-resolution final export.
Uses MoviePy + FFmpeg. No LLM.
"""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import settings
from services.timeline_service import load_timeline
from services.render_service import (
    build_base_clip, apply_effects, apply_text_overlays,
    apply_image_overlays, apply_scene_audio, apply_global_audio,
    concatenate_with_transitions,
)

_tasks: dict = {}


def create_render_task(project_id: str, export_format: str) -> str:
    task_id = str(uuid.uuid4())
    _tasks[task_id] = {
        "task_id": task_id,
        "status": "queued",
        "progress_percent": 0,
        "export_url": None,
        "file_size_bytes": None,
        "error_message": None,
        "project_id": project_id,
        "export_format": export_format,
    }
    return task_id


def get_render_status(task_id: str) -> dict:
    return _tasks.get(task_id, {"task_id": task_id, "status": "not_found"})


def validate_for_render(timeline) -> list:
    """Pre-render validation per RENDERING_LOGIC.md rules."""
    errors = []
    if timeline.total_duration <= 0:
        errors.append("total_duration must be > 0")
    for scene in timeline.scenes:
        if scene.status == "error":
            errors.append(f"Scene {scene.scene_id} has error status")
        for clip in scene.clips:
            if not Path(clip.source_file).exists():
                errors.append(f"CLIP_FILE_NOT_FOUND: {clip.source_file}")
        for img in scene.image_overlays:
            if not Path(img.file_path).exists():
                errors.append(f"IMAGE_FILE_NOT_FOUND: {img.file_path}")
        for audio in scene.audio_tracks:
            if not Path(audio.file_path).exists():
                errors.append(f"SCENE_AUDIO_FILE_NOT_FOUND: {audio.file_path}")
    for audio in timeline.global_audio:
        if not Path(audio.file_path).exists():
            errors.append(f"AUDIO_FILE_NOT_FOUND: {audio.file_path}")
    return errors


async def run_render(task_id: str) -> None:
    """Actually run the final render (called as background task)."""
    task = _tasks.get(task_id)
    if not task:
        return

    _tasks[task_id]["status"] = "processing"
    project_id = task["project_id"]
    export_format = task.get("export_format", "mp4")

    scene_clips = []
    final = None
    try:
        timeline = load_timeline(project_id)

        validation_errors = validate_for_render(timeline)
        if validation_errors:
            _tasks[task_id]["status"] = "error"
            _tasks[task_id]["error_message"] = "; ".join(validation_errors)
            return

        resolution = (timeline.resolution.width, timeline.resolution.height)
        scenes = sorted(timeline.scenes, key=lambda s: s.scene_index)

        total = len(scenes)
        for i, scene in enumerate(scenes):
            clip = build_base_clip(scene, resolution)
            clip = apply_effects(clip, scene.effects)
            clip = apply_text_overlays(clip, scene.text_overlays, timeline.fps)
            clip = apply_image_overlays(clip, scene.image_overlays)
            clip = apply_scene_audio(clip, scene)
            scene_clips.append(clip)
            _tasks[task_id]["progress_percent"] = int((i + 1) / total * 90)

        final = concatenate_with_transitions(scene_clips, scenes)
        final = apply_global_audio(final, timeline.global_audio)

        out_dir = settings.EXPORTS_DIR / project_id
        out_dir.mkdir(parents=True, exist_ok=True)

        ext = "mp4" if export_format == "mp4" else "webm"
        codec = "libx264" if export_format == "mp4" else "libvpx-vp9"
        audio_codec = "aac" if export_format == "mp4" else "libopus"
        out_path = out_dir / f"final_{timeline.timeline_id}_v{timeline.version}.{ext}"

        final.write_videofile(
            str(out_path),
            fps=timeline.fps,
            codec=codec,
            audio_codec=audio_codec,
            bitrate="8000k",
            logger=None,
            verbose=False,
        )

        file_size = out_path.stat().st_size if out_path.exists() else 0

        _tasks[task_id]["status"] = "complete"
        _tasks[task_id]["progress_percent"] = 100
        _tasks[task_id]["export_url"] = f"/exports/{project_id}/final_{timeline.timeline_id}_v{timeline.version}.{ext}"
        _tasks[task_id]["file_size_bytes"] = file_size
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
