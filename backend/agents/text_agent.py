"""
Text Agent — generate/rephrase text content for scenes.
"""
from __future__ import annotations
from models.timeline import Scene
from services.openai_service import call_gpt4o

SYSTEM_PROMPT = """You are the Text Agent for StoryHack, an AI video editing system.
Generate or rephrase text content for video scenes.
Output ONLY valid JSON:
{
  "suggested_content": "string",
  "style_suggestions": {
    "font_size": int,
    "font_family": "string",
    "color": "hex string",
    "bold": bool,
    "alignment": "left|center|right"
  },
  "confidence": 0.0_to_1.0,
  "source_reference": "string"
}
Rules:
- Never fabricate facts not in the source document or scene context.
- Always include source_reference.
"""


async def generate_text_content(scene: dict, tone: str, source_ref: str) -> dict:
    user_prompt = f"""Action: generate
Tone: {tone}
Source reference: {source_ref}
Scene context: {scene}
Generate a concise text overlay for this scene."""
    return await call_gpt4o(SYSTEM_PROMPT, user_prompt)


async def rephrase_text(content: str, tone: str) -> dict:
    user_prompt = f"""Action: rephrase
Original content: "{content}"
Tone: {tone}
Rephrase this text."""
    return await call_gpt4o(SYSTEM_PROMPT, user_prompt)
