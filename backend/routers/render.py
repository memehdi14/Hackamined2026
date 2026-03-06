"""
Render router — export video, poll status.
"""
from __future__ import annotations
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from agents.render_agent import create_render_task, get_render_status, run_render
from services.timeline_service import load_timeline

router = APIRouter(prefix="/api/render", tags=["render"])


class RenderRequest(BaseModel):
    project_id: str
    export_format: str = "mp4"


@router.post("/export")
async def export_video(body: RenderRequest, background_tasks: BackgroundTasks):
    """
    Validate timeline and kick off async final render.
    Returns task_id immediately.
    """
    try:
        tl = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {body.project_id}")

    # Pre-render validation
    from agents.render_agent import validate_for_render
    errors = validate_for_render(tl)
    if errors:
        raise HTTPException(status_code=422, detail={"validation_errors": errors})

    task_id = create_render_task(body.project_id, body.export_format)
    background_tasks.add_task(run_render, task_id)
    return {"task_id": task_id, "status": "queued"}


@router.get("/status/{task_id}")
async def render_status(task_id: str):
    """Poll final render status."""
    status = get_render_status(task_id)
    if status.get("status") == "not_found":
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return status
