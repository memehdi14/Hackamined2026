"""
Preview router — generate preview, poll status.
"""
from __future__ import annotations
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from agents.preview_agent import create_preview_task, get_preview_status, run_preview

router = APIRouter(prefix="/api/preview", tags=["preview"])


class PreviewRequest(BaseModel):
    project_id: str
    scene_ids: List[str] = []
    full_preview: bool = False


@router.post("/generate")
async def generate_preview(body: PreviewRequest, background_tasks: BackgroundTasks):
    """
    Kick off an async preview render. Returns task_id immediately.
    """
    task_id = create_preview_task(body.project_id, body.scene_ids, body.full_preview)
    background_tasks.add_task(run_preview, task_id)
    return {"task_id": task_id, "status": "queued"}


@router.get("/status/{task_id}")
async def preview_status(task_id: str):
    """Poll preview render status."""
    status = get_preview_status(task_id)
    if status.get("status") == "not_found":
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")
    return status
