"""
Manuscript Pipeline Router
POST /api/manuscript/{project_id}/start           — set manuscript text, run Stage 1 (sections)
GET  /api/manuscript/{project_id}                 — get full pipeline state

--- Stage 1: Sections ---
PATCH /api/manuscript/{project_id}/sections/{section_id}  — edit a single section (HITL)
POST  /api/manuscript/{project_id}/sections/reorder       — reorder sections (HITL)
POST  /api/manuscript/{project_id}/sections/approve       — approve all / advance to Stage 2

--- Stage 2: Summaries ---
PATCH /api/manuscript/{project_id}/summaries/{summary_id} — edit a summary (HITL)
POST  /api/manuscript/{project_id}/summaries/regenerate/{summary_id} — re-run AI for one (HITL)
POST  /api/manuscript/{project_id}/summaries/approve      — approve all / advance to Stage 3

--- Stage 3: Blueprints ---
PATCH /api/manuscript/{project_id}/blueprints/{blueprint_id} — edit a blueprint (HITL)
POST  /api/manuscript/{project_id}/blueprints/regenerate/{blueprint_id} — re-run AI (HITL)
POST  /api/manuscript/{project_id}/blueprints/approve     — approve all / advance to Stage 4

--- Stage 4: Visuals ---
PATCH /api/manuscript/{project_id}/visuals/{visuals_id}   — edit prompts / toggle approach (HITL)
POST  /api/manuscript/{project_id}/visuals/approve        — approve all / trigger generation

--- Finalize ---
POST  /api/manuscript/{project_id}/finalize               — build timeline.json → enter editor
"""
from __future__ import annotations
from typing import List, Optional

from fastapi import APIRouter, HTTPException, File, UploadFile, BackgroundTasks
from pydantic import BaseModel

from models.manuscript import (
    ManuscriptPipeline,
    ManuscriptSection,
    SectionSummary,
    SceneBlueprint,
    SceneVisuals,
    ImageAsset,
    VideoAsset,
)
from services.manuscript_service import (
    save_pipeline,
    load_pipeline,
    pipeline_exists,
    finalize_pipeline_to_timeline,
)
from services.timeline_service import load_timeline
from agents.manuscript_agent import run_manuscript_agent_safe
from agents.summary_agent import run_summary_agent_batch, run_summary_agent
from agents.scene_builder_agent import run_scene_builder_batch, run_scene_builder_agent
from agents.visual_strategy_agent import run_visual_strategy_batch, run_visual_strategy_agent

router = APIRouter(prefix="/api/manuscript", tags=["manuscript"])


# ─── Helpers ────────────────────────────────────────────────────────────────

def _get_pipeline(project_id: str) -> ManuscriptPipeline:
    if not pipeline_exists(project_id):
        raise HTTPException(404, f"No manuscript pipeline for project {project_id}")
    return load_pipeline(project_id)


# ─── Start ──────────────────────────────────────────────────────────────────

class StartRequest(BaseModel):
    manuscript_text: str


@router.post("/{project_id}/start")
async def start_pipeline(project_id: str, body: StartRequest):
    """
    Accepts raw manuscript text, runs Stage 1 (sectioning), returns sections for HITL review.
    Safe to call again to re-process — replaces existing pipeline.
    """
    pipeline = ManuscriptPipeline(
        project_id=project_id,
        manuscript_text=body.manuscript_text,
        status="sections",
    )

    sections = await run_manuscript_agent_safe(body.manuscript_text)
    pipeline.sections = sections
    save_pipeline(project_id, pipeline)

    return {"status": "sections", "sections": [s.model_dump() for s in sections]}


# ─── PDF Upload → Manuscript ────────────────────────────────────────────────

@router.post("/{project_id}/upload-pdf")
async def upload_pdf_to_pipeline(project_id: str, file: UploadFile = File(...)):
    """
    Upload a PDF file, extract its text, and start the manuscript pipeline.
    This is a convenience endpoint that combines PDF extraction + pipeline start.
    """
    from services.pdf_service import extract_pdf_text, get_pdf_metadata
    from config import settings
    import tempfile

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are accepted")

    contents = await file.read()
    # Save to a temp file for PyPDF2
    upload_dir = settings.UPLOADS_DIR / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = upload_dir / (file.filename or "manuscript.pdf")
    with open(pdf_path, "wb") as f:
        f.write(contents)

    try:
        pdf_text = extract_pdf_text(str(pdf_path))
        pdf_meta = get_pdf_metadata(str(pdf_path))
    except FileNotFoundError:
        raise HTTPException(400, "PDF file could not be saved — check disk space")
    except Exception as e:
        # Return partial result if we got some text before the error
        error_msg = str(e)
        if "decrypt" in error_msg.lower() or "password" in error_msg.lower():
            raise HTTPException(422, "This PDF is encrypted/password-protected. Please provide an unlocked PDF.")
        raise HTTPException(422, f"PDF parsing error: {error_msg}. Try a simpler PDF or paste text directly.")

    if not pdf_text.strip():
        raise HTTPException(422, "No text content could be extracted from this PDF")

    # Start the manuscript pipeline with extracted text
    pipeline = ManuscriptPipeline(
        project_id=project_id,
        manuscript_text=pdf_text,
        status="sections",
    )

    sections = await run_manuscript_agent_safe(pdf_text)
    pipeline.sections = sections
    save_pipeline(project_id, pipeline)

    return {
        "status": "sections",
        "sections": [s.model_dump() for s in sections],
        "pdf_metadata": pdf_meta,
        "extracted_length": len(pdf_text),
    }


# ─── Get pipeline state ──────────────────────────────────────────────────────

@router.get("/{project_id}")
async def get_pipeline(project_id: str):
    """Return full pipeline state."""
    return _get_pipeline(project_id).model_dump()


# ─── Stage 1: Sections (HITL) ───────────────────────────────────────────────

class SectionPatch(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    approved: Optional[bool] = None
    notes: Optional[str] = None


@router.patch("/{project_id}/sections/{section_id}")
async def patch_section(project_id: str, section_id: str, body: SectionPatch):
    """Edit or approve a single section."""
    pipeline = _get_pipeline(project_id)
    section = next((s for s in pipeline.sections if s.section_id == section_id), None)
    if not section:
        raise HTTPException(404, f"Section {section_id} not found")

    if body.title is not None:
        section.title = body.title
        section.user_edited = True
    if body.content is not None:
        section.content = body.content
        section.word_count = len(body.content.split())
        section.user_edited = True
    if body.approved is not None:
        section.approved = body.approved
    if body.notes is not None:
        section.notes = body.notes

    save_pipeline(project_id, pipeline)
    return section.model_dump()


class ReorderRequest(BaseModel):
    ordered_ids: List[str]  # section_ids in desired order


@router.post("/{project_id}/sections/reorder")
async def reorder_sections(project_id: str, body: ReorderRequest):
    """Reorder sections by providing a new ordered list of section_ids."""
    pipeline = _get_pipeline(project_id)
    id_to_section = {s.section_id: s for s in pipeline.sections}

    reordered: List[ManuscriptSection] = []
    for new_idx, sid in enumerate(body.ordered_ids):
        if sid not in id_to_section:
            raise HTTPException(400, f"Unknown section_id: {sid}")
        s = id_to_section[sid]
        s.order = new_idx
        reordered.append(s)

    pipeline.sections = reordered
    save_pipeline(project_id, pipeline)
    return {"sections": [s.model_dump() for s in pipeline.sections]}


@router.post("/{project_id}/sections/approve")
async def approve_sections(project_id: str):
    """
    Mark all sections as approved and run Stage 2 (summarization) on approved sections.
    Returns summaries for HITL review.
    """
    pipeline = _get_pipeline(project_id)

    # Auto-approve any not yet individually approved
    for s in pipeline.sections:
        s.approved = True

    pipeline.sections_approved = True
    pipeline.status = "summaries"

    summaries = await run_summary_agent_batch(pipeline.sections)
    pipeline.summaries = summaries
    save_pipeline(project_id, pipeline)

    return {"status": "summaries", "summaries": [s.model_dump() for s in summaries]}


# ─── Stage 2: Summaries (HITL) ──────────────────────────────────────────────

class SummaryPatch(BaseModel):
    summary: Optional[str] = None
    key_points: Optional[List[str]] = None
    suggested_duration: Optional[float] = None
    tone: Optional[str] = None
    depth: Optional[str] = None
    approved: Optional[bool] = None
    notes: Optional[str] = None


@router.patch("/{project_id}/summaries/{summary_id}")
async def patch_summary(project_id: str, summary_id: str, body: SummaryPatch):
    """Edit or approve a single summary."""
    pipeline = _get_pipeline(project_id)
    sm = next((s for s in pipeline.summaries if s.summary_id == summary_id), None)
    if not sm:
        raise HTTPException(404, f"Summary {summary_id} not found")

    if body.summary is not None:
        sm.summary = body.summary
        sm.user_edited = True
    if body.key_points is not None:
        sm.key_points = body.key_points
        sm.user_edited = True
    if body.suggested_duration is not None:
        sm.suggested_duration = body.suggested_duration
    if body.tone is not None:
        sm.tone = body.tone  # type: ignore[assignment]
    if body.depth is not None:
        sm.depth = body.depth  # type: ignore[assignment]
    if body.approved is not None:
        sm.approved = body.approved
    if body.notes is not None:
        sm.notes = body.notes

    save_pipeline(project_id, pipeline)
    return sm.model_dump()


@router.post("/{project_id}/summaries/regenerate/{summary_id}")
async def regenerate_summary(project_id: str, summary_id: str):
    """Re-run the Summary Agent for a single summary (HITL re-roll)."""
    pipeline = _get_pipeline(project_id)
    sm = next((s for s in pipeline.summaries if s.summary_id == summary_id), None)
    if not sm:
        raise HTTPException(404, f"Summary {summary_id} not found")

    section = next((s for s in pipeline.sections if s.section_id == sm.section_id), None)
    if not section:
        raise HTTPException(404, "Parent section not found")

    new_summary = await run_summary_agent(section)
    new_summary.summary_id = sm.summary_id  # keep same id so frontend can update in-place
    new_summary.approved = False

    idx = next(i for i, s in enumerate(pipeline.summaries) if s.summary_id == summary_id)
    pipeline.summaries[idx] = new_summary
    save_pipeline(project_id, pipeline)
    return new_summary.model_dump()


@router.post("/{project_id}/summaries/approve")
async def approve_summaries(project_id: str):
    """
    Mark all summaries approved and run Stage 3 (scene blueprints).
    Returns blueprints for HITL review.
    """
    pipeline = _get_pipeline(project_id)
    for s in pipeline.summaries:
        s.approved = True

    pipeline.summaries_approved = True
    pipeline.status = "scenes"

    blueprints = await run_scene_builder_batch(pipeline.summaries)
    pipeline.blueprints = blueprints
    save_pipeline(project_id, pipeline)

    return {"status": "scenes", "blueprints": [b.model_dump() for b in blueprints]}


# ─── Stage 3: Blueprints (HITL) ─────────────────────────────────────────────

class BlueprintPatch(BaseModel):
    scene_title: Optional[str] = None
    narration_script: Optional[str] = None
    on_screen_text: Optional[List[str]] = None
    visual_approach: Optional[str] = None
    duration: Optional[float] = None
    transition_in: Optional[str] = None
    transition_out: Optional[str] = None
    approved: Optional[bool] = None
    notes: Optional[str] = None


@router.patch("/{project_id}/blueprints/{blueprint_id}")
async def patch_blueprint(project_id: str, blueprint_id: str, body: BlueprintPatch):
    """Edit or approve a single blueprint."""
    pipeline = _get_pipeline(project_id)
    bp = next((b for b in pipeline.blueprints if b.blueprint_id == blueprint_id), None)
    if not bp:
        raise HTTPException(404, f"Blueprint {blueprint_id} not found")

    if body.scene_title is not None:
        bp.scene_title = body.scene_title
        bp.user_edited = True
    if body.narration_script is not None:
        bp.narration_script = body.narration_script
        bp.user_edited = True
    if body.on_screen_text is not None:
        bp.on_screen_text = body.on_screen_text
        bp.user_edited = True
    if body.visual_approach is not None:
        bp.visual_approach = body.visual_approach  # type: ignore[assignment]
        bp.user_edited = True
    if body.duration is not None:
        bp.duration = body.duration
    if body.transition_in is not None:
        bp.transition_in = body.transition_in  # type: ignore[assignment]
    if body.transition_out is not None:
        bp.transition_out = body.transition_out  # type: ignore[assignment]
    if body.approved is not None:
        bp.approved = body.approved
    if body.notes is not None:
        bp.notes = body.notes

    save_pipeline(project_id, pipeline)
    return bp.model_dump()


@router.post("/{project_id}/blueprints/regenerate/{blueprint_id}")
async def regenerate_blueprint(project_id: str, blueprint_id: str):
    """Re-run Scene Builder Agent for a single blueprint (HITL re-roll)."""
    pipeline = _get_pipeline(project_id)
    bp = next((b for b in pipeline.blueprints if b.blueprint_id == blueprint_id), None)
    if not bp:
        raise HTTPException(404, f"Blueprint {blueprint_id} not found")

    summary = next((s for s in pipeline.summaries if s.section_id == bp.section_id), None)
    if not summary:
        raise HTTPException(404, "Parent summary not found")

    new_bp = await run_scene_builder_agent(summary)
    new_bp.blueprint_id = bp.blueprint_id
    new_bp.approved = False

    idx = next(i for i, b in enumerate(pipeline.blueprints) if b.blueprint_id == blueprint_id)
    pipeline.blueprints[idx] = new_bp
    save_pipeline(project_id, pipeline)
    return new_bp.model_dump()


@router.post("/{project_id}/blueprints/approve")
async def approve_blueprints(project_id: str):
    """
    Mark all blueprints approved and run Stage 4 (visual strategy).
    Returns visual plans for HITL review of prompts.
    """
    pipeline = _get_pipeline(project_id)
    for b in pipeline.blueprints:
        b.approved = True

    pipeline.blueprints_approved = True
    pipeline.status = "visuals"

    scene_visuals = await run_visual_strategy_batch(pipeline.blueprints)
    pipeline.scene_visuals = scene_visuals
    save_pipeline(project_id, pipeline)

    return {"status": "visuals", "scene_visuals": [sv.model_dump() for sv in scene_visuals]}


# ─── Stage 4: Visuals (HITL) ────────────────────────────────────────────────

class ImageAssetPatch(BaseModel):
    asset_id: str
    prompt: Optional[str] = None
    display_duration: Optional[float] = None
    order: Optional[int] = None
    custom_file_path: Optional[str] = None


class VideoAssetPatch(BaseModel):
    prompt: Optional[str] = None
    custom_file_path: Optional[str] = None


class VisualsPatch(BaseModel):
    visual_approach: Optional[str] = None   # toggle between "images" / "direct_video"
    image_assets: Optional[List[ImageAssetPatch]] = None
    video_asset: Optional[VideoAssetPatch] = None
    approved: Optional[bool] = None
    notes: Optional[str] = None


@router.patch("/{project_id}/visuals/{visuals_id}")
async def patch_visuals(project_id: str, visuals_id: str, body: VisualsPatch):
    """Edit prompts, swap approach, or approve a visual plan."""
    pipeline = _get_pipeline(project_id)
    sv = next((v for v in pipeline.scene_visuals if v.visuals_id == visuals_id), None)
    if not sv:
        raise HTTPException(404, f"SceneVisuals {visuals_id} not found")

    if body.visual_approach is not None:
        sv.visual_approach = body.visual_approach  # type: ignore[assignment]
        sv.approach_locked = False  # allow re-edit after toggle

    if body.image_assets is not None:
        id_map = {a.asset_id: a for a in sv.image_assets}
        for patch in body.image_assets:
            asset = id_map.get(patch.asset_id)
            if asset:
                if patch.prompt is not None:
                    asset.prompt = patch.prompt
                    asset.user_overridden = True
                if patch.display_duration is not None:
                    asset.display_duration = patch.display_duration
                if patch.order is not None:
                    asset.order = patch.order
                if patch.custom_file_path is not None:
                    asset.custom_file_path = patch.custom_file_path
                    asset.user_overridden = True

    if body.video_asset is not None and sv.video_asset:
        if body.video_asset.prompt is not None:
            sv.video_asset.prompt = body.video_asset.prompt
            sv.video_asset.user_overridden = True
        if body.video_asset.custom_file_path is not None:
            sv.video_asset.custom_file_path = body.video_asset.custom_file_path
            sv.video_asset.user_overridden = True

    if body.approved is not None:
        sv.approved = body.approved
    if body.notes is not None:
        sv.notes = body.notes

    save_pipeline(project_id, pipeline)
    return sv.model_dump()


@router.post("/{project_id}/visuals/regenerate/{visuals_id}")
async def regenerate_visuals(project_id: str, visuals_id: str):
    """Re-run Visual Strategy Agent for a single scene (HITL re-roll)."""
    pipeline = _get_pipeline(project_id)
    sv = next((v for v in pipeline.scene_visuals if v.visuals_id == visuals_id), None)
    if not sv:
        raise HTTPException(404, f"SceneVisuals {visuals_id} not found")

    bp = next((b for b in pipeline.blueprints if b.blueprint_id == sv.blueprint_id), None)
    if not bp:
        raise HTTPException(404, "Parent blueprint not found")

    new_sv = await run_visual_strategy_agent(bp)
    new_sv.visuals_id = sv.visuals_id
    new_sv.approved = False

    idx = next(i for i, v in enumerate(pipeline.scene_visuals) if v.visuals_id == visuals_id)
    pipeline.scene_visuals[idx] = new_sv
    save_pipeline(project_id, pipeline)
    return new_sv.model_dump()


@router.post("/{project_id}/visuals/approve")
async def approve_visuals(project_id: str):
    """
    Mark all visuals approved.
    Asset generation (images / video) happens separately at finalize time
    or can be triggered explicitly by the user.
    Pipeline status → 'generating' placeholder; actual generation is async.
    """
    pipeline = _get_pipeline(project_id)
    for sv in pipeline.scene_visuals:
        sv.approved = True
    pipeline.visuals_approved = True
    pipeline.status = "generating"
    save_pipeline(project_id, pipeline)
    return {"status": "generating", "message": "Visuals approved. Call /finalize to build the timeline."}


# ─── Finalize → Enter Editor ─────────────────────────────────────────────────

@router.post("/{project_id}/finalize")
async def finalize(project_id: str, background_tasks: BackgroundTasks):
    """
    Convert the fully approved pipeline into a timeline.json,
    then kick off video generation (images + TTS + render) in background.
    """
    pipeline = _get_pipeline(project_id)

    if not pipeline.sections_approved:
        raise HTTPException(400, "Sections not yet approved")
    if not pipeline.summaries_approved:
        raise HTTPException(400, "Summaries not yet approved")
    if not pipeline.blueprints_approved:
        raise HTTPException(400, "Blueprints not yet approved")
    if not pipeline.visuals_approved:
        raise HTTPException(400, "Visuals not yet approved")

    # Validate pipeline has content
    if not pipeline.sections:
        raise HTTPException(400, "No sections in pipeline")
    if not pipeline.blueprints:
        raise HTTPException(400, "No blueprints generated")

    # Get project name
    from config import settings
    import json as _json
    meta_path = settings.PROJECTS_DIR / project_id / "metadata.json"
    project_name = "Untitled Project"
    if meta_path.exists():
        with open(meta_path) as f:
            project_name = _json.load(f).get("project_name", project_name)

    timeline = finalize_pipeline_to_timeline(project_id, pipeline, project_name)

    pipeline.status = "complete"
    save_pipeline(project_id, pipeline)

    # Kick off video generation in background (images + TTS + MoviePy render)
    from services.visual_generation_service import generate_manuscript_video
    background_tasks.add_task(generate_manuscript_video, project_id)

    return {
        "status": "complete",
        "message": "Timeline built — generating video in background.",
        "timeline_id": timeline.timeline_id,
        "total_duration": timeline.total_duration,
        "scene_count": len(timeline.scenes),
        "editor_url": f"/editor/{project_id}",
    }


@router.post("/{project_id}/generate-video")
async def generate_video_endpoint(project_id: str, background_tasks: BackgroundTasks):
    """
    Manually trigger video generation for a finalized manuscript pipeline.
    Useful if the auto-generation after finalize didn't run or needs re-running.
    """
    from services.visual_generation_service import generate_manuscript_video
    from services.auto_process_service import _set_status

    pipeline = _get_pipeline(project_id)
    if pipeline.status != "complete":
        raise HTTPException(400, "Pipeline must be finalized before generating video")

    background_tasks.add_task(generate_manuscript_video, project_id)
    return {"status": "generating", "message": "Video generation started in background"}


# ─── Fast-Track: Approve All Stages & Build ──────────────────────────────────

@router.post("/{project_id}/fast-track")
async def fast_track(project_id: str, background_tasks: BackgroundTasks):
    """
    Fast-track through all remaining pipeline stages in the background:
    - Runs AI for any un-generated stages (summaries, blueprints, visuals)
    - Auto-approves everything
    - Builds timeline and kicks off video generation
    Returns immediately so the frontend doesn't time out.
    """
    pipeline = _get_pipeline(project_id)

    if pipeline.status == "complete":
        return {
            "status": pipeline.status,
            "message": "Pipeline already finalized.",
            "editor_url": f"/editor/{project_id}",
        }

    # Mark as processing and dispatch everything to background
    pipeline.status = "fast-tracking"
    save_pipeline(project_id, pipeline)
    background_tasks.add_task(_fast_track_background, project_id)

    return {
        "status": "fast-tracking",
        "message": "Fast-track started — processing all stages in background.",
        "editor_url": f"/editor/{project_id}",
    }


async def _fast_track_background(project_id: str):
    """Run all remaining manuscript pipeline stages + video generation in background."""
    import logging
    log = logging.getLogger(__name__)
    try:
        pipeline = load_pipeline(project_id)

        # Stage 1 → 2: Generate summaries if not done
        if pipeline.status in ("sections", "fast-tracking") and not pipeline.sections_approved:
            log.info("[fast-track %s] Generating summaries…", project_id)
            for s in pipeline.sections:
                s.approved = True
            pipeline.sections_approved = True
            summaries = await run_summary_agent_batch(pipeline.sections)
            pipeline.summaries = summaries
            pipeline.status = "summaries"
            save_pipeline(project_id, pipeline)

        # Stage 2 → 3: Generate blueprints if not done
        if not pipeline.summaries_approved:
            log.info("[fast-track %s] Generating blueprints…", project_id)
            for s in pipeline.summaries:
                s.approved = True
            pipeline.summaries_approved = True
            blueprints = await run_scene_builder_batch(pipeline.summaries)
            pipeline.blueprints = blueprints
            pipeline.status = "scenes"
            save_pipeline(project_id, pipeline)

        # Stage 3 → 4: Generate visuals if not done
        if not pipeline.blueprints_approved:
            log.info("[fast-track %s] Generating visual strategy…", project_id)
            for b in pipeline.blueprints:
                b.approved = True
            pipeline.blueprints_approved = True
            scene_visuals = await run_visual_strategy_batch(pipeline.blueprints)
            pipeline.scene_visuals = scene_visuals
            pipeline.status = "visuals"
            save_pipeline(project_id, pipeline)

        # Stage 4 → generating: Approve visuals
        if not pipeline.visuals_approved:
            for sv in pipeline.scene_visuals:
                sv.approved = True
            pipeline.visuals_approved = True
            pipeline.status = "generating"
            save_pipeline(project_id, pipeline)

        # Finalize: Build timeline + generate video
        from config import settings as _settings
        import json as _json
        meta_path = _settings.PROJECTS_DIR / project_id / "metadata.json"
        project_name = "Untitled Project"
        if meta_path.exists():
            with open(meta_path) as f:
                project_name = _json.load(f).get("project_name", project_name)

        log.info("[fast-track %s] Building timeline…", project_id)
        timeline = finalize_pipeline_to_timeline(project_id, pipeline, project_name)
        pipeline.status = "complete"
        save_pipeline(project_id, pipeline)

        log.info("[fast-track %s] Starting video generation…", project_id)
        from services.visual_generation_service import generate_manuscript_video
        await generate_manuscript_video(project_id)

    except Exception as exc:
        log.error("[fast-track %s] FAILED: %s", project_id, exc, exc_info=True)
        try:
            pipeline = load_pipeline(project_id)
            pipeline.status = "error"
            save_pipeline(project_id, pipeline)
        except Exception:
            pass
