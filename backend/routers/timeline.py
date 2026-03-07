"""
Timeline router — apply commands, undo, get timeline.
Only the Timeline Agent writes to timeline.json.
"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path

from services.timeline_service import (
    load_timeline, save_timeline, save_version_snapshot,
    get_timeline_summary
)
from config import settings
from agents.timeline_agent import apply_command_batch
from models.commands import CommandBatch
from routers.intent import get_pending_batch, remove_pending_batch

router = APIRouter(prefix="/api/timeline", tags=["timeline"])


class ApplyRequest(BaseModel):
    project_id: str
    batch_id: str


class UndoRequest(BaseModel):
    project_id: str


@router.post("/apply")
async def apply_commands(body: ApplyRequest):
    """
    1. Load stored command batch by batch_id
    2. Load timeline
    3. Timeline Agent applies commands
    4. Save updated timeline
    5. Return affected scene IDs + new version
    """
    batch_data = get_pending_batch(body.batch_id)
    if not batch_data:
        raise HTTPException(status_code=404, detail=f"Command batch not found: {body.batch_id}")

    batch = CommandBatch.model_validate(batch_data)

    try:
        timeline = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {body.project_id}")

    # Save snapshot before mutation
    save_version_snapshot(body.project_id, timeline)

    updated_tl, errors = apply_command_batch(batch, timeline)
    if errors:
        # Create a human-readable error message
        friendly = "; ".join(errors)
        raise HTTPException(status_code=422, detail=f"Could not apply edits: {friendly}")

    save_timeline(body.project_id, updated_tl)
    remove_pending_batch(body.batch_id)

    affected = []
    for entry in updated_tl.timeline_history[-1:]:
        for cmd in entry.commands_applied:
            # Collect scene IDs from commands that affect scenes
            if cmd.get("target_type") == "scene":
                affected.append(cmd.get("target_id", ""))

    return {
        "success": True,
        "new_version": updated_tl.version,
        "affected_scene_ids": list(set(affected)),
        "preview_invalidated": True,
    }


@router.post("/undo")
async def undo_timeline(body: UndoRequest):
    """Revert timeline to (version - 1)."""
    try:
        timeline = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {body.project_id}")

    if timeline.version <= 1:
        raise HTTPException(status_code=400, detail="No previous version to undo to")

    prev_version = timeline.version - 1
    from services.timeline_service import get_version
    try:
        prev_tl = get_version(body.project_id, prev_version)
    except FileNotFoundError:
        # Fallback: use last history entry snapshot
        if timeline.timeline_history and len(timeline.timeline_history) >= 2:
            snapshot = timeline.timeline_history[-2].snapshot
            from models.timeline import Timeline
            prev_tl = Timeline.model_validate(snapshot)
        else:
            raise HTTPException(status_code=400, detail="No undo snapshot available")

    save_timeline(body.project_id, prev_tl)
    return {
        "success": True,
        "new_version": prev_tl.version,
        "affected_scene_ids": [],
        "preview_invalidated": True,
    }


@router.get("/{project_id}")
async def get_timeline(project_id: str):
    """Return current timeline.json."""
    try:
        timeline = load_timeline(project_id)
        return timeline.model_dump(by_alias=True, exclude_none=False)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Timeline not found: {project_id}")


class GenerateNarrationRequest(BaseModel):
    project_id: str
    scene_id: str


@router.post("/generate-narration")
async def generate_narration(body: GenerateNarrationRequest):
    """
    Use AI to generate narration for a scene based on its label, duration, and position.
    Saves it directly to the timeline.
    """
    try:
        timeline = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {body.project_id}")

    scene = None
    for s in timeline.scenes:
        if s.scene_id == body.scene_id:
            scene = s
            break
    if not scene:
        raise HTTPException(status_code=404, detail=f"Scene not found: {body.scene_id}")

    # Build context from all scenes
    scene_context = []
    for s in sorted(timeline.scenes, key=lambda x: x.scene_index):
        scene_context.append(f"Scene {s.scene_index + 1}: \"{s.label}\" ({s.duration:.1f}s)")

    def _resolve_image_path(raw_path: str) -> str | None:
        """Resolve stored image path (absolute/relative/uploads URL form) to local file path."""
        if not raw_path:
            return None
        p = Path(raw_path)
        if p.is_absolute() and p.exists():
            return str(p)

        normalized = raw_path.replace("\\", "/")
        marker = "/uploads/"
        idx = normalized.lower().find(marker)
        rel = normalized[idx + len(marker):] if idx != -1 else normalized.lstrip("/")
        if rel.lower().startswith("uploads/"):
            rel = rel[8:]

        candidate = settings.UPLOADS_DIR / rel
        if candidate.exists():
            return str(candidate)
        return None

    def _extract_scene_reference_frames() -> list[str]:
        """Fallback: extract a few representative frames from scene clips."""
        refs: list[str] = []
        out_dir = settings.PREVIEWS_DIR / body.project_id / "narration_refs"
        out_dir.mkdir(parents=True, exist_ok=True)

        for clip_idx, clip in enumerate(scene.clips or []):
            source = Path(clip.source_file)
            if not source.exists():
                continue
            try:
                from moviepy import VideoFileClip  # type: ignore[import-not-found]
                from PIL import Image

                with VideoFileClip(str(source)) as video:
                    if not video.duration or video.duration <= 0:
                        continue

                    start = float(max(0.0, clip.source_start))
                    end = float(max(start, clip.source_end))
                    mid = (start + end) / 2.0
                    timestamps = [start, mid, max(start, end - 0.1)]

                    for frame_idx, t in enumerate(timestamps):
                        safe_t = max(0.0, min(t, float(video.duration) - 0.05))
                        frame = video.get_frame(safe_t)
                        out_path = out_dir / f"{scene.scene_id}_c{clip_idx}_f{frame_idx}.jpg"
                        Image.fromarray(frame).save(out_path, format="JPEG", quality=85)
                        refs.append(str(out_path))
                        if len(refs) >= 3:
                            return refs
            except Exception:
                continue

        return refs

    image_paths: list[str] = []
    image_notes: list[str] = []
    for img in scene.image_overlays or []:
        resolved = _resolve_image_path(img.file_path)
        if resolved:
            image_paths.append(resolved)
        image_notes.append(
            f"id={img.image_id}, label={img.label or '(none)'}, "
            f"time={img.start_time:.1f}-{img.end_time:.1f}s"
        )

    # If no image overlays, extract frame references from source video clips.
    if not image_paths:
        image_paths = _extract_scene_reference_frames()
        if image_paths:
            image_notes.append(f"auto-extracted scene frames: {len(image_paths)}")

    clip_notes: list[str] = []
    for c in scene.clips or []:
        clip_notes.append(f"{Path(c.source_file).name}: {c.source_start:.1f}-{c.source_end:.1f}s")

    from services.openai_service import call_gpt4o, call_gpt4o_multimodal_json
    system = (
        "You are a professional video narration writer. "
        "Generate natural, engaging voiceover for one scene. "
        "Use attached image evidence as primary visual context when available. "
        "Do not invent visual details not present in the images. "
        "If evidence is limited, keep the narration accurate and general. "
        "Match scene duration at roughly 2-3 words per second. "
        "Output ONLY valid JSON: {\"narration\": \"...\"}."
    )
    user = (
        f"Video: \"{timeline.project_name}\"\n"
        f"All scenes: {'; '.join(scene_context)}\n\n"
        f"Generate narration for Scene {scene.scene_index + 1}: \"{scene.label}\" "
        f"(duration: {scene.duration:.1f}s)\n"
        f"Scene clips: {'; '.join(clip_notes) or '(none)'}\n"
        f"Scene image overlays: {'; '.join(image_notes) or '(none)'}\n"
        f"Existing narration: {scene.narration_script or '(none)'}"
    )

    try:
        if image_paths:
            result = await call_gpt4o_multimodal_json(system, user, image_paths=image_paths)
        else:
            result = await call_gpt4o(system, user, json_mode=True)
        narration = result.get("narration", "")
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to generate narration")

    # Save snapshot before mutation
    save_version_snapshot(body.project_id, timeline)
    scene.narration_script = narration
    timeline.version += 1

    # ── Auto-generate subtitle overlays from narration ──
    # Split narration into sentence-sized chunks and space them across scene duration
    from models.timeline import TextOverlay, Position, TextStyle
    import re as _re, uuid as _uuid

    # Remove any previous auto-generated subtitles
    scene.text_overlays = [
        t for t in (scene.text_overlays or [])
        if t.source_reference != "auto_subtitle"
    ]

    # Split into sentences (or short chunks)
    sentences = [s.strip() for s in _re.split(r'(?<=[.!?])\s+', narration) if s.strip()]
    if sentences:
        chunk_dur = scene.duration / len(sentences)
        for i, sentence in enumerate(sentences):
            start = round(i * chunk_dur, 2)
            end = round((i + 1) * chunk_dur, 2)
            sub = TextOverlay(
                text_id=str(_uuid.uuid4()),
                content=sentence,
                start_time=start,
                end_time=end,
                position=Position(x=0.5, y=0.85),
                style=TextStyle(
                    font_size=32,
                    font_family="Poppins",
                    color="#FFFFFF",
                    background_color="rgba(0,0,0,0.5)",
                    bold=True,
                    alignment="center",
                ),
                animation="fade_in",
                source_reference="auto_subtitle",
            )
            scene.text_overlays.append(sub)

    # Generate TTS voiceover from narration text
    voiceover_url = None
    try:
        from services.openai_service import generate_tts
        from models.timeline import AudioTrack
        import uuid

        tts_filename = f"{scene.scene_id}_voiceover.mp3"
        tts_dir = settings.UPLOADS_DIR / body.project_id
        tts_dir.mkdir(parents=True, exist_ok=True)
        tts_path = tts_dir / tts_filename

        await generate_tts(narration, tts_path, voice="alloy")

        # Remove any existing voiceover audio tracks for this scene
        scene.audio_tracks = [
            t for t in (scene.audio_tracks or [])
            if t.audio_type != "voiceover"
        ]

        # Add new voiceover track spanning the scene duration
        voiceover_track = AudioTrack(
            audio_id=str(uuid.uuid4()),
            file_path=str(tts_path),
            start_time=0.0,
            end_time=scene.duration,
            volume=1.0,
            fade_in=0.3,
            fade_out=0.3,
            audio_type="voiceover",
        )
        if not hasattr(scene, "audio_tracks") or scene.audio_tracks is None:
            scene.audio_tracks = []
        scene.audio_tracks.append(voiceover_track)
        voiceover_url = f"/uploads/{body.project_id}/{tts_filename}"
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"TTS generation failed (narration saved without audio): {e}")

    save_timeline(body.project_id, timeline)

    return {
        "success": True,
        "narration": narration,
        "voiceover_url": voiceover_url,
        "new_version": timeline.version,
    }


# ───────────────────────────────────────────────────────────────────────────
# DETECT CONTENT — GPT-4o Vision identifies text, diagrams, objects in scene
# ───────────────────────────────────────────────────────────────────────────

class DetectContentRequest(BaseModel):
    project_id: str
    scene_id: str


@router.post("/detect-content")
async def detect_content(body: DetectContentRequest):
    """
    Extract frames from a scene's clips and use GPT-4o Vision to identify
    on-screen text, diagrams, logos, and notable objects.
    Returns structured detection results the UI can display.
    """
    try:
        timeline = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Project not found")

    scene = next((s for s in timeline.scenes if s.scene_id == body.scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Extract representative frames from scene clips
    frame_paths: list[str] = []
    out_dir = settings.PREVIEWS_DIR / body.project_id / "detect_frames"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Import once outside the loop — not per-clip
    from moviepy import VideoFileClip
    from PIL import Image

    for clip_idx, clip in enumerate(scene.clips or []):
        source = Path(clip.source_file)
        if not source.exists():
            continue
        try:

            with VideoFileClip(str(source)) as video:
                if not video.duration or video.duration <= 0:
                    continue
                start = max(0.0, clip.source_start)
                end = max(start, clip.source_end)
                # Sample 4 frames across the clip for better coverage
                n_frames = 4
                for fi in range(n_frames):
                    t = start + (end - start) * fi / max(n_frames - 1, 1)
                    safe_t = max(0.0, min(t, video.duration - 0.05))
                    frame = video.get_frame(safe_t)
                    fp = out_dir / f"{scene.scene_id}_c{clip_idx}_f{fi}.jpg"
                    Image.fromarray(frame).save(fp, format="JPEG", quality=90)
                    frame_paths.append(str(fp))
        except Exception:
            continue

    if not frame_paths:
        return {"success": True, "detections": [], "message": "No frames could be extracted"}

    from services.openai_service import call_gpt4o_multimodal_json

    system = (
        "You are a video content analysis expert. Analyze the provided video frames and identify:\n"
        "1. On-screen TEXT (titles, captions, watermarks, code, labels) — include exact text content\n"
        "2. DIAGRAMS or charts (flowcharts, graphs, architecture diagrams)\n"
        "3. LOGOS or brand elements\n"
        "4. Notable OBJECTS that could be edited (people, products, backgrounds)\n\n"
        "For each detection, provide:\n"
        "- type: 'text' | 'diagram' | 'logo' | 'object'\n"
        "- content: the actual text or description\n"
        "- position: approximate region ('top-left', 'center', 'bottom', etc.)\n"
        "- bbox: normalized rectangle for the primary occurrence as {x,y,width,height} in range 0..1\n"
        "- confidence: 0.0 to 1.0\n"
        "- editable: true if this could realistically be replaced/edited in a video editor\n"
        "- suggestion: a brief note on what could be done (e.g., 'Replace with your brand logo')\n\n"
        "Output ONLY valid JSON: {\"detections\": [...]}"
    )
    user = (
        f"Scene: \"{scene.label}\" (duration: {scene.duration:.1f}s)\n"
        f"Analyze these {len(frame_paths)} frames and identify all visible content."
    )

    try:
        result = await call_gpt4o_multimodal_json(system, user, image_paths=frame_paths)
        detections = result.get("detections", [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vision analysis failed: {e}")

    # Persist detected elements to timeline so replace_element commands can reference them
    from models.timeline import DetectedElement
    scene.detected_elements = []

    def _norm01(v):
        try:
            fv = float(v)
            return max(0.0, min(1.0, fv))
        except Exception:
            return None

    for d in detections:
        bbox = d.get("bbox") if isinstance(d, dict) else None
        bx = by = bw = bh = None
        if isinstance(bbox, dict):
            bx = _norm01(bbox.get("x"))
            by = _norm01(bbox.get("y"))
            bw = _norm01(bbox.get("width"))
            bh = _norm01(bbox.get("height"))
        elem = DetectedElement(
            element_type=d.get("type", "object"),
            content=d.get("content", ""),
            original_content=d.get("content", ""),
            position=d.get("position", "center"),
            bbox_x=bx,
            bbox_y=by,
            bbox_width=bw,
            bbox_height=bh,
            confidence=float(d.get("confidence", 0.5)),
            editable=bool(d.get("editable", True)),
            suggestion=d.get("suggestion", ""),
        )
        scene.detected_elements.append(elem)
    save_timeline(body.project_id, timeline)

    return {
        "success": True,
        "detections": detections,
        "frames_analyzed": len(frame_paths),
    }
