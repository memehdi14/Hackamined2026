"""
Timeline service — Load, save, validate, version timeline.json.
Rule: Timeline Agent is the ONLY component that writes to timeline.json.
"""
from __future__ import annotations
import json
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from config import settings
from models.timeline import Timeline, TimelineVersion


def _timeline_path(project_id: str) -> Path:
    return settings.PROJECTS_DIR / project_id / "timeline.json"


def _snapshot_path(project_id: str, version: int) -> Path:
    return settings.PROJECTS_DIR / project_id / f"timeline_v{version}.json"


def _read_json_with_retry(path: Path, retries: int = 3, delay_s: float = 0.04) -> dict:
    """
    Read JSON with a short retry window to tolerate transient partial reads
    while another process is atomically swapping timeline files.
    """
    last_err: Optional[Exception] = None
    for i in range(retries):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            last_err = e
            if i < retries - 1:
                time.sleep(delay_s)
                continue
            raise
        except OSError as e:
            last_err = e
            if i < retries - 1:
                time.sleep(delay_s)
                continue
            raise
    if last_err:
        raise last_err
    raise RuntimeError(f"Failed to read JSON: {path}")


def _atomic_write_json(path: Path, payload: dict, replace_retries: int = 6, replace_delay_s: float = 0.02) -> None:
    """Write JSON atomically via temp file + replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.stem}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with open(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, default=str)
            f.flush()
        last_err: Optional[Exception] = None
        for i in range(replace_retries):
            try:
                tmp_path.replace(path)
                last_err = None
                break
            except PermissionError as e:
                last_err = e
                if i < replace_retries - 1:
                    time.sleep(replace_delay_s)
                    continue
                raise
        if last_err:
            raise last_err
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def create_timeline(project_id: str, source_document: str, project_name: str = "Untitled Project") -> Timeline:
    """Create a new empty timeline for a project and persists it."""
    tl = Timeline(
        project_name=project_name,
        source_document=source_document,
    )
    # Create initial history entry
    tl.timeline_history = [
        TimelineVersion(
            version=1,
            timestamp=datetime.now(timezone.utc).isoformat(),
            changed_by="user",
            commands_applied=[],
            snapshot={},
        )
    ]
    save_timeline(project_id, tl)
    return tl


def populate_from_video(
    project_id: str,
    timeline: Timeline,
    source_path: str,
    duration: float,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
) -> Timeline:
    """
    Populate a timeline with an initial Scene + Clip from a probed video file.
    Called once after project creation so the editor isn't blank.
    """
    from models.timeline import Scene, Clip, Resolution

    # Set timeline metadata from video probe
    timeline.resolution = Resolution(width=width, height=height)
    timeline.fps = fps
    timeline.total_duration = round(duration, 3)

    # Create initial clip spanning the full video
    clip = Clip(
        source_file=source_path,
        source_start=0.0,
        source_end=round(duration, 3),
        timeline_start=0.0,
        timeline_end=round(duration, 3),
        volume=0.8,
        playback_rate=1.0,
        muted=False,
    )

    # Create initial scene wrapping the clip
    scene = Scene(
        scene_index=0,
        label="Full Video",
        status="ready",
        start_time=0.0,
        end_time=round(duration, 3),
        duration=round(duration, 3),
        source_reference=source_path,
        clips=[clip],
        visual_type="video_clip",
        narration_script="",
    )

    timeline.scenes = [scene]
    save_timeline(project_id, timeline)
    return timeline


def load_timeline(project_id: str) -> Timeline:
    """Load timeline.json from disk."""
    path = _timeline_path(project_id)
    if not path.exists():
        raise FileNotFoundError(f"Timeline not found for project: {project_id}")
    data = _read_json_with_retry(path)
    return Timeline.model_validate(data)


def save_timeline(project_id: str, timeline: Timeline) -> None:
    """Persist timeline to disk. Only call from Timeline Agent."""
    path = _timeline_path(project_id)
    timeline.updated_at = datetime.now(timezone.utc).isoformat()
    _atomic_write_json(path, timeline.model_dump(by_alias=False))


def save_version_snapshot(project_id: str, timeline: Timeline) -> None:
    """Save a versioned snapshot of the timeline."""
    path = _snapshot_path(project_id, timeline.version)
    _atomic_write_json(path, timeline.model_dump(by_alias=False))


def get_version(project_id: str, version: int) -> Timeline:
    """Load a specific version snapshot from disk."""
    path = _snapshot_path(project_id, version)
    if not path.exists():
        raise FileNotFoundError(f"Version snapshot not found: v{version} for project {project_id}")
    data = _read_json_with_retry(path)
    return Timeline.model_validate(data)


def increment_version(timeline: Timeline) -> Timeline:
    """Increment timeline version counter."""
    timeline.version += 1
    return timeline


def get_timeline_summary(timeline: Timeline) -> dict:
    """Return a condensed summary for agent context (avoids sending full timeline to LLM)."""
    scenes_summary = []
    total_text_overlays = 0
    total_image_overlays = 0
    total_effects = 0

    for s in timeline.scenes:
        total_text_overlays += len(s.text_overlays)
        total_image_overlays += len(s.image_overlays)
        total_effects += len(s.effects)

        scene_data = {
            "scene_id": s.scene_id,
            "scene_index": s.scene_index,
            "label": s.label,
            "status": s.status,
            "start_time": s.start_time,
            "end_time": s.end_time,
            "duration": s.duration,
            "visual_type": s.visual_type,
            "narration_script": s.narration_script[:120] if s.narration_script else "",
            "text_overlays": [
                {"text_id": t.text_id, "content": t.content,
                 "start_time": t.start_time, "end_time": t.end_time,
                 "style": {"font_size": t.style.font_size, "color": t.style.color, "bold": t.style.bold} if t.style else {}}
                for t in s.text_overlays
            ],
            "image_overlays": [
                {"image_id": img.image_id, "file_path": img.file_path,
                 "start_time": img.start_time, "end_time": img.end_time}
                for img in s.image_overlays
            ],
            "clips": [
                {"clip_id": c.clip_id, "source_file": c.source_file,
                 "timeline_start": c.timeline_start, "timeline_end": c.timeline_end}
                for c in s.clips
            ],
            "effects": [
                {"effect_id": e.effect_id, "effect_type": e.effect_type,
                 "start_time": e.start_time, "end_time": e.end_time}
                for e in s.effects
            ],
            "detected_elements": [
                {"element_id": de.element_id, "element_type": de.element_type,
                 "content": de.content, "position": de.position,
                 "editable": de.editable, "replaced": de.replaced,
                 "suggestion": de.suggestion}
                for de in (s.detected_elements or [])
            ],
        }
        scenes_summary.append(scene_data)

    return {
        "timeline_id": timeline.timeline_id,
        "project_name": timeline.project_name,
        "version": timeline.version,
        "total_duration": timeline.total_duration,
        "fps": timeline.fps,
        "resolution": timeline.resolution.model_dump(),
        "total_text_overlays": total_text_overlays,
        "total_image_overlays": total_image_overlays,
        "total_effects": total_effects,
        "note": (
            "Text/images visible in the source video are detected in detected_elements. "
            "Use replace_element to replace them with new overlays. "
            "text_overlays and image_overlays listed here are editable directly."
        ) if total_text_overlays == 0 and total_image_overlays == 0 else None,
        "scenes": scenes_summary,
        "global_audio": [
            {"audio_id": a.audio_id, "audio_type": a.audio_type,
             "start_time": a.start_time, "end_time": a.end_time}
            for a in timeline.global_audio
        ],
    }


def validate_timeline(timeline: Timeline) -> List[str]:
    """Validate timeline state. Returns list of error strings."""
    errors: List[str] = []
    if timeline.total_duration < 0:
        errors.append("total_duration must be >= 0")
    for scene in timeline.scenes:
        if scene.end_time <= scene.start_time:
            errors.append(f"Scene {scene.scene_id}: end_time <= start_time")
        for text in scene.text_overlays:
            if text.start_time < scene.start_time or text.end_time > scene.end_time:
                errors.append(f"Text {text.text_id} out of scene bounds")
        for img in scene.image_overlays:
            if img.start_time < scene.start_time or img.end_time > scene.end_time:
                errors.append(f"Image {img.image_id} out of scene bounds")
        for eff in scene.effects:
            if eff.start_time < scene.start_time or eff.end_time > scene.end_time:
                errors.append(f"Effect {eff.effect_id} out of scene bounds")
    return errors


def recalculate_durations(timeline: Timeline) -> Timeline:
    """Recalculate total_duration and scene durations after structural changes."""
    for scene in timeline.scenes:
        scene.duration = round(scene.end_time - scene.start_time, 6)
    if timeline.scenes:
        timeline.total_duration = round(
            max(s.end_time for s in timeline.scenes), 6
        )
    else:
        timeline.total_duration = 0.0
    return timeline
