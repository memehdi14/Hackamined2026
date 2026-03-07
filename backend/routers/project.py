"""
Project router — create project, get project metadata.
"""
from __future__ import annotations
import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from config import settings
from services.timeline_service import create_timeline, load_timeline, get_timeline_summary, populate_from_video
from services.file_service import validate_extension, save_upload, save_upload_streamed
from services.auto_process_service import auto_process_project, get_processing_status

router = APIRouter(prefix="/api/project", tags=["project"])


def _probe_and_populate(project_id: str, timeline, source_path: str) -> None:
    """
    Probe video with ffprobe for duration/resolution/fps and populate Scene 1 + Clip.
    Called synchronously during project creation so the editor is never blank.
    """
    import subprocess

    duration = 0.0
    width, height, fps = 1920, 1080, 30

    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=width,height,r_frame_rate,duration",
                "-show_entries", "format=duration",
                "-of", "json",
                source_path,
            ],
            capture_output=True, text=True, timeout=15,
        )
        if probe.returncode == 0:
            import json as _json
            info = _json.loads(probe.stdout)
            # Duration
            fmt_dur = info.get("format", {}).get("duration")
            if fmt_dur:
                duration = float(fmt_dur)
            # Stream info
            streams = info.get("streams", [])
            if streams:
                s = streams[0]
                width = int(s.get("width", 1920))
                height = int(s.get("height", 1080))
                rfr = s.get("r_frame_rate", "30/1")
                if "/" in str(rfr):
                    num, den = rfr.split("/")
                    fps = round(int(num) / max(int(den), 1))
                else:
                    fps = int(float(rfr))
    except Exception:
        pass

    if duration <= 0:
        # Fallback: try simple duration probe
        try:
            dur_probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", source_path],
                capture_output=True, text=True, timeout=10,
            )
            duration = float(dur_probe.stdout.strip()) if dur_probe.stdout.strip() else 30.0
        except Exception:
            duration = 30.0

    populate_from_video(project_id, timeline, source_path, duration, width, height, fps)


@router.post("/create")
async def create_project(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    project_name: str = Form(""),
):
    """
    Accept a file upload (PDF, MP4, MP3, PNG, JPG).
    Create project directory, save file, create initial timeline.json.
    """
    if not validate_extension(file.filename or ""):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.filename}. "
                   "Supported: .pdf, .mp4, .mp3, .png, .jpg"
        )

    project_id = str(uuid.uuid4())
    source_path = await save_upload_streamed(project_id, file.filename or "upload", file)

    # Use the submitted project_name; fall back to filename stem
    derived_name = Path(file.filename or "Untitled").stem.replace("_", " ").title()
    project_name = (project_name.strip() or derived_name)
    file_ext = Path(file.filename or "").suffix.lower()
    timeline = create_timeline(project_id, source_path, project_name)

    # Only probe+populate for actual video/audio files, NOT PDFs
    if file_ext != ".pdf":
        await asyncio.to_thread(_probe_and_populate, project_id, timeline, source_path)

    # Save project metadata
    meta_dir = settings.PROJECTS_DIR / project_id
    meta_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "project_id": project_id,
        "project_name": project_name,
        "source_file_path": source_path,
        "source_type": "pdf" if file_ext == ".pdf" else "video",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(meta_dir / "metadata.json", "w") as f:
        json.dump(meta, f, indent=2)

    if file_ext == ".pdf":
        # PDF flow: extract text and auto-start manuscript pipeline
        background_tasks.add_task(_auto_start_pdf_pipeline, project_id, source_path, project_name)

        return {
            "project_id": project_id,
            "project_name": project_name,
            "source_file_path": source_path,
            "source_type": "pdf",
        }

    # Kick off background auto-processing (audio extraction + scene generation)
    background_tasks.add_task(auto_process_project, project_id, source_path, project_name)

    return {
        "project_id": project_id,
        "project_name": project_name,
        "source_file_path": source_path,
        "source_type": "video",
    }


async def _auto_start_pdf_pipeline(project_id: str, source_path: str, project_name: str):
    """Background task: extract PDF text → create timeline → auto-start manuscript pipeline."""
    from services.pdf_service import extract_pdf_text
    from services.auto_process_service import _set_status

    _set_status(project_id, "processing", "Extracting text from PDF…")

    try:
        pdf_text = extract_pdf_text(source_path)
        if not pdf_text.strip():
            _set_status(project_id, "error", "Could not extract text from PDF — the file may be scanned or locked. Try a text-based PDF.")
            return
    except Exception as e:
        _set_status(project_id, "error", f"PDF text extraction failed: {e}")
        return

    # Text extracted successfully — now run manuscript sectioning AI
    try:
        _set_status(project_id, "processing", "Running manuscript sectioning AI…")

        from models.manuscript import ManuscriptPipeline
        from agents.manuscript_agent import run_manuscript_agent_safe
        from services.manuscript_service import save_pipeline

        pipeline = ManuscriptPipeline(
            project_id=project_id,
            manuscript_text=pdf_text,
            status="sections",
        )
        sections = await run_manuscript_agent_safe(pdf_text)
        pipeline.sections = sections
        save_pipeline(project_id, pipeline)

        _set_status(project_id, "done", f"PDF processed — {len(sections)} sections ready for review")

    except Exception as e:
        _set_status(project_id, "error", f"PDF processing failed: {e}")


@router.get("/{project_id}/processing-status")
async def processing_status(project_id: str):
    """Return auto-processing status (processing | done | error | idle)."""
    return get_processing_status(project_id)


@router.post("/{project_id}/extract-audio")
async def extract_audio(project_id: str):
    """
    Extract audio track from the source video file using FFmpeg.
    Saves as uploads/{project_id}/audio_extracted.aac and adds to global_audio.
    """
    import subprocess
    from services.timeline_service import load_timeline, save_timeline
    from models.timeline import AudioTrack

    meta_path = settings.PROJECTS_DIR / project_id / "metadata.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")

    with open(meta_path) as f:
        metadata = json.load(f)

    source_path = Path(metadata.get("source_file_path", ""))
    if not source_path.exists():
        raise HTTPException(status_code=404, detail="Source file not found")

    out_path = settings.UPLOADS_DIR / project_id / "audio_extracted.aac"

    # Only extract if not already done
    if not out_path.exists():
        cmd = [
            "ffmpeg", "-y", "-i", str(source_path),
            "-vn", "-acodec", "aac", "-b:a", "128k", str(out_path)
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail=f"FFmpeg error: {result.stderr[-500:]}")
        except FileNotFoundError:
            raise HTTPException(status_code=500, detail="FFmpeg not installed on this server")
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=500, detail="Audio extraction timed out")

    # Get duration via ffprobe
    duration = 0.0
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(out_path)],
            capture_output=True, text=True, timeout=10
        )
        duration = float(probe.stdout.strip()) if probe.stdout.strip() else 0.0
    except Exception:
        pass

    # Add to timeline global_audio if not already there
    try:
        timeline = load_timeline(project_id)
        already = any("audio_extracted" in a.file_path for a in timeline.global_audio)
        if not already:
            timeline.global_audio.append(AudioTrack(
                file_path=str(out_path),
                start_time=0.0,
                end_time=duration,
                volume=0.8,
                audio_type="voiceover",
            ))
            save_timeline(project_id, timeline)
    except Exception:
        pass

    return {
        "status": "extracted",
        "audio_path": str(out_path),
        "audio_url": f"/uploads/{project_id}/audio_extracted.aac",
        "duration": duration,
    }


@router.get("/{project_id}")
async def get_project(project_id: str):
    """Return project metadata + timeline summary."""
    meta_path = settings.PROJECTS_DIR / project_id / "metadata.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")

    with open(meta_path) as f:
        metadata = json.load(f)

    try:
        timeline = load_timeline(project_id)
        summary = get_timeline_summary(timeline)
    except FileNotFoundError:
        summary = {}

    return {
        "project_id": project_id,
        "metadata": metadata,
        "timeline_summary": summary,
    }
