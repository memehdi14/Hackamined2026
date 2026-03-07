"""
Auto-Process Service
Runs automatically after a video is uploaded:
  1. Extract audio track via FFmpeg
  2. Transcribe audio via OpenAI Whisper
  3. Get video duration via ffprobe
  4. Call GPT-4o to generate initial scenes using the real transcript
  5. Write scenes to timeline.json so the editor is ready immediately
"""
from __future__ import annotations
import asyncio
import json
import subprocess
from pathlib import Path
from typing import Optional

from config import settings
from models.timeline import Timeline, Scene, Clip, AudioTrack
from services.timeline_service import load_timeline, save_timeline
from services.openai_service import call_gpt4o, get_client

# ─── Processing status (persisted to disk for crash recovery) ────────────────
_status: dict = {}


def _status_file(project_id: str) -> Path:
    return settings.PROJECTS_DIR / project_id / "processing_status.json"


def get_processing_status(project_id: str) -> dict:
    # Check in-memory cache first
    if project_id in _status:
        return _status[project_id]
    # Fall back to disk
    sf = _status_file(project_id)
    if sf.exists():
        try:
            return json.loads(sf.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"status": "idle", "message": ""}


def _set_status(project_id: str, status: str, message: str = "") -> None:
    entry = {"status": status, "message": message}
    _status[project_id] = entry
    # Persist to disk
    try:
        sf = _status_file(project_id)
        sf.parent.mkdir(parents=True, exist_ok=True)
        sf.write_text(json.dumps(entry), encoding="utf-8")
    except Exception:
        pass


# ─── FFmpeg/ffprobe helpers ──────────────────────────────────────────────────

def _get_video_duration(source_path: str) -> float:
    """Return video duration in seconds via ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                source_path,
            ],
            capture_output=True, text=True, timeout=30,
        )
        return float(result.stdout.strip()) if result.stdout.strip() else 0.0
    except Exception:
        return 0.0


def _extract_audio(project_id: str, source_path: str) -> Optional[str]:
    """
    Extract audio to uploads/{project_id}/audio_extracted.aac.
    Returns the file path string, or None on failure.
    """
    out_path = settings.UPLOADS_DIR / project_id / "audio_extracted.aac"
    if out_path.exists():
        return str(out_path)
    try:
        result = subprocess.run(
            [
                "ffmpeg", "-y", "-i", source_path,
                "-vn", "-acodec", "aac", "-b:a", "128k",
                str(out_path),
            ],
            capture_output=True, text=True, timeout=120,
        )
        return str(out_path) if out_path.exists() else None
    except Exception:
        return None


# ─── Whisper transcription ──────────────────────────────────────────────────

async def _transcribe_audio(audio_path: str) -> str:
    """
    Transcribe audio file using OpenAI Whisper API.
    Returns transcript text, or empty string on failure.
    """
    try:
        client = get_client()
        audio_file = Path(audio_path)
        if not audio_file.exists() or audio_file.stat().st_size == 0:
            return ""
        with open(audio_path, "rb") as f:
            response = await client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="text",
            )
        return str(response).strip() if response else ""
    except Exception:
        return ""


# ─── Scene generation via GPT-4o ────────────────────────────────────────────

_SCENE_SYSTEM_PROMPT = """You are an expert video editor AI.
Given a video's title, total duration, and the actual audio transcript from the video,
generate a well-structured list of scenes that cover the full duration.
Each scene should be a meaningful segment of the video.

The narration_script for each scene MUST be taken directly from the transcript.
Split the transcript among scenes based on timing. Do NOT make up narration — use the actual words from the transcript.
If the transcript is empty (no speech in video), leave narration_script as an empty string.

You MUST output ONLY valid JSON with this exact structure:
{
  "scenes": [
    {
      "label": "Scene title (max 6 words)",
      "duration": <float seconds>,
      "clip_start": <float, start in source video>,
      "clip_end": <float, end in source video>,
      "narration_script": "Actual words from the transcript for this segment"
    }
  ]
}

Rules:
- Scenes must be contiguous — clip_start of scene N = clip_end of scene N-1.
- First scene clip_start = 0.0, last scene clip_end = total_duration exactly.
- Aim for 3–6 scenes; each should be meaningful not trivially short.
- narration_script MUST contain the real words spoken in that time segment, or "" if no speech.
- Output ONLY valid JSON. No other text.
"""


async def _generate_scenes_gpt(project_name: str, total_duration: float, transcript: str = "") -> list:
    user_prompt = (
        f"Video title: \"{project_name}\"\n"
        f"Total duration: {total_duration:.1f} seconds\n\n"
    )
    if transcript:
        user_prompt += f"Audio transcript from the video:\n\"\"\"\n{transcript}\n\"\"\"\n\n"
    else:
        user_prompt += "Audio transcript: (no speech detected in this video)\n\n"
    user_prompt += "Generate scenes for this video. Use the actual transcript words for narration_script."
    try:
        raw = await call_gpt4o(_SCENE_SYSTEM_PROMPT, user_prompt, json_mode=True)
        # json_mode=True always returns a dict
        if isinstance(raw, dict):
            for key in ("scenes", "data", "result"):
                if isinstance(raw.get(key), list):
                    return raw[key]
        if isinstance(raw, list):
            return raw
        return []
    except Exception:
        return []


# ─── Main entry point ────────────────────────────────────────────────────────

async def auto_process_project(project_id: str, source_path: str, project_name: str) -> None:
    """
    Called as a FastAPI BackgroundTask immediately after project creation.
    Mutates timeline.json with audio + scenes + video metadata.
    """
    _set_status(project_id, "processing", "Extracting audio…")

    # 1. Probe video metadata (duration, resolution, fps) — run in thread to avoid blocking event loop
    try:
        from services.video_service import probe_video
        meta = await asyncio.to_thread(probe_video, source_path)
        duration = meta.get("duration", 0.0)
        width = meta.get("width", 1920)
        height = meta.get("height", 1080)
        fps = meta.get("fps", 30)
    except Exception:
        duration = await asyncio.to_thread(_get_video_duration, source_path)
        width, height, fps = 1920, 1080, 30

    if duration <= 0:
        duration = 30.0
        _set_status(project_id, "processing", "⚠ Could not detect video duration — using 30s fallback")

    # 2. Extract audio — run in thread to avoid blocking event loop
    audio_path = await asyncio.to_thread(_extract_audio, project_id, source_path)

    # 3. Transcribe audio with Whisper
    transcript = ""
    if audio_path:
        _set_status(project_id, "processing", "Transcribing audio…")
        transcript = await _transcribe_audio(audio_path)

    _set_status(project_id, "processing", "Generating scenes with AI…")

    # 4. Generate scenes from GPT-4o using real transcript
    scene_defs = await _generate_scenes_gpt(project_name, duration, transcript)

    # Fallback: create a single scene covering the full video
    if not scene_defs:
        scene_defs = [{
            "label": project_name,
            "duration": duration,
            "clip_start": 0.0,
            "clip_end": duration,
            "narration_script": transcript or "",
        }]

    # 4. Write to timeline — replace the single initial scene with AI-generated scenes
    try:
        timeline = load_timeline(project_id)

        # Only split into multiple scenes if we got more than 1 from GPT
        # (the single-scene fallback is already set by populate_from_video)
        if len(scene_defs) <= 1 and len(timeline.scenes) >= 1:
            # Just update the existing scene's narration if we got one
            if scene_defs and timeline.scenes:
                timeline.scenes[0].narration_script = scene_defs[0].get("narration_script", "")
                if scene_defs[0].get("label"):
                    timeline.scenes[0].label = scene_defs[0]["label"]
            save_timeline(project_id, timeline)
            _set_status(project_id, "done", f"Ready — {len(timeline.scenes)} scene{'s' if len(timeline.scenes) != 1 else ''}, {round(duration)}s")
            return

        # Build Scene objects
        scenes = []
        cursor = 0.0
        for i, sd in enumerate(scene_defs):
            scene_duration = float(sd.get("duration", 5.0))
            clip_start = float(sd.get("clip_start", cursor))
            clip_end = float(sd.get("clip_end", clip_start + scene_duration))
            scene_end = round(cursor + scene_duration, 3)

            scene = Scene(
                scene_index=i,
                label=sd.get("label", f"Scene {i + 1}"),
                status="draft",
                start_time=round(cursor, 3),
                end_time=scene_end,
                duration=round(scene_duration, 3),
                source_reference=source_path,
                narration_script=sd.get("narration_script", ""),
                visual_type="video_clip",
                clips=[
                    Clip(
                        source_file=source_path,
                        source_start=clip_start,
                        source_end=clip_end,
                        timeline_start=round(cursor, 3),
                        timeline_end=scene_end,
                    )
                ],
            )
            scenes.append(scene)
            cursor = scene_end

        timeline.scenes = scenes
        timeline.total_duration = round(cursor, 3)

        # Auto-add fade transitions between scenes for professional feel
        from models.timeline import TransitionObject, SceneTransitions
        for i, scene in enumerate(scenes):
            trans_in = TransitionObject(transition_type="fade", duration=0.5) if i > 0 else None
            trans_out = TransitionObject(transition_type="fade", duration=0.5) if i < len(scenes) - 1 else None
            if trans_in or trans_out:
                scene.transitions = SceneTransitions(in_transition=trans_in, out_transition=trans_out)

        # Set video metadata from probe
        from models.timeline import Resolution
        timeline.resolution = Resolution(width=width, height=height)
        timeline.fps = fps

        # Add extracted audio to global_audio
        if audio_path:
            timeline.global_audio = [
                AudioTrack(
                    file_path=audio_path,
                    start_time=0.0,
                    end_time=duration,
                    volume=0.8,
                    audio_type="voiceover",
                )
            ]

        save_timeline(project_id, timeline)

        # 5. Auto-detect content in each scene (text, diagrams, logos)
        _set_status(project_id, "processing", "Detecting on-screen content…")
        try:
            await _auto_detect_content(project_id, timeline)
            save_timeline(project_id, timeline)
        except Exception:
            pass  # Non-critical: timeline is still usable without detections

        _set_status(project_id, "done", f"Ready — {len(scenes)} scenes, {round(duration)}s")

    except Exception as e:
        _set_status(project_id, "error", str(e))


# ─── Auto content detection per scene ───────────────────────────────────────

async def _auto_detect_content(project_id: str, timeline: Timeline) -> None:
    """Run GPT-4o Vision on each scene to detect text/diagrams/logos/objects."""
    from models.timeline import DetectedElement
    from services.openai_service import call_gpt4o_multimodal_json
    from PIL import Image

    from moviepy import VideoFileClip

    out_dir = settings.PREVIEWS_DIR / project_id / "detect_frames"
    out_dir.mkdir(parents=True, exist_ok=True)

    for scene in timeline.scenes:
        frame_paths: list[str] = []
        for clip_idx, clip in enumerate(scene.clips or []):
            source = Path(clip.source_file)
            if not source.exists():
                continue
            # Skip non-video files (PDFs, images, audio) — MoviePy can't open them
            ext = source.suffix.lower()
            if ext in (".pdf", ".doc", ".docx", ".txt", ".mp3", ".aac", ".wav"):
                continue
            try:
                with VideoFileClip(str(source)) as video:
                    if not video.duration or video.duration <= 0:
                        continue
                    start = max(0.0, clip.source_start)
                    end = max(start, clip.source_end)
                    # Sample 3 frames: start, middle, end
                    for fi, frac in enumerate([0.1, 0.5, 0.9]):
                        t = start + (end - start) * frac
                        safe_t = max(0.0, min(t, video.duration - 0.05))
                        frame = video.get_frame(safe_t)
                        fp = out_dir / f"{scene.scene_id}_c{clip_idx}_f{fi}.jpg"
                        Image.fromarray(frame).save(fp, format="JPEG", quality=85)
                        frame_paths.append(str(fp))
            except Exception:
                continue

        if not frame_paths:
            continue

        system = (
            "You are a video content analysis expert. Analyze these frames and identify:\n"
            "1. On-screen TEXT — titles, captions, watermarks, code, labels (include exact text)\n"
            "2. DIAGRAMS or charts — flowcharts, graphs, bar charts, pie charts, architecture diagrams\n"
            "3. LOGOS or brand elements\n"
            "4. Notable OBJECTS that could be edited\n\n"
            "For each detection provide:\n"
            "- type: 'text' | 'diagram' | 'logo' | 'object'\n"
            "- content: the actual text or description\n"
            "- position: approximate region ('top-left', 'center', 'bottom', etc.)\n"
            "- bbox: normalized rectangle for primary occurrence as {x,y,width,height} in range 0..1\n"
            "- confidence: 0.0 to 1.0\n"
            "- editable: true if this could realistically be replaced/edited\n"
            "- suggestion: brief note on what could be done\n\n"
            "Output ONLY valid JSON: {\"detections\": [...]}\n"
            "If nothing notable is found, return {\"detections\": []}"
        )
        user = (
            f"Scene: \"{scene.label}\" (duration: {scene.duration:.1f}s)\n"
            f"Analyze these {len(frame_paths)} frames."
        )

        try:
            result = await call_gpt4o_multimodal_json(system, user, image_paths=frame_paths)
            detections = result.get("detections", [])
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
        except Exception:
            continue
