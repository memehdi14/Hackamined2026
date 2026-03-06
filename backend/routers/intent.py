"""
Intent router — POST /api/intent
Runs Intent Agent then Command Planner Agent.
Returns command batch for user approval. Does NOT apply anything.
"""
from __future__ import annotations
import json
import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.timeline_service import load_timeline
from agents.intent_agent import run_intent_agent
from agents.command_planner_agent import run_command_planner
from config import Settings

logger = logging.getLogger(__name__)

_settings = Settings()
router = APIRouter(prefix="/api/intent", tags=["intent"])

# Disk-backed storage for pending command batches (survives server reloads)
_BATCH_DIR = Path(_settings.PROJECTS_DIR) / "_pending_batches"
_BATCH_DIR.mkdir(parents=True, exist_ok=True)


class ChatHistoryItem(BaseModel):
    role: str
    text: str

class IntentRequest(BaseModel):
    project_id: str
    user_message: str
    chat_history: list[ChatHistoryItem] = []


@router.post("")
async def process_intent(body: IntentRequest):
    """
    1. Load timeline
    2. Run Intent Agent → IntentObject
    3. If ambiguous → return clarification_question
    4. Run Command Planner → CommandBatch
    5. Store batch in memory
    6. Return batch to frontend (NOT applied yet)
    """
    try:
        timeline = load_timeline(body.project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {body.project_id}")

    # Step 1: Intent Agent — pass conversation context
    history_text = ""
    if body.chat_history:
        recent = body.chat_history[-10:]  # Last 10 messages max
        history_text = "\n".join(
            f"{'User' if m.role == 'user' else 'AI'}: {m.text}" for m in recent
        )
    try:
        intent = await run_intent_agent(body.user_message, timeline, history_text)
    except Exception as e:
        logger.exception("Intent Agent failed")
        raise HTTPException(status_code=500, detail=f"Intent Agent error: {e}")

    if intent.is_ambiguous:
        return {
            "is_ambiguous": True,
            "clarification_question": intent.clarification_question,
            "command_batch": None,
            "intent": intent.model_dump(),
        }

    # Step 2: Command Planner
    try:
        batch = await run_command_planner(intent, timeline)
    except Exception as e:
        logger.exception("Command Planner failed")
        raise HTTPException(status_code=500, detail=f"Command Planner error: {e}")

    # Store batch to disk for later approval (survives server reloads)
    _store_pending_batch(batch.batch_id, batch.model_dump())

    return {
        "is_ambiguous": False,
        "clarification_question": None,
        "command_batch": batch.model_dump(),
        "intent": intent.model_dump(),
    }


def _store_pending_batch(batch_id: str, data: dict) -> None:
    path = _BATCH_DIR / f"{batch_id}.json"
    path.write_text(json.dumps(data), encoding="utf-8")


def get_pending_batch(batch_id: str) -> Optional[dict]:
    path = _BATCH_DIR / f"{batch_id}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def remove_pending_batch(batch_id: str) -> None:
    path = _BATCH_DIR / f"{batch_id}.json"
    path.unlink(missing_ok=True)
