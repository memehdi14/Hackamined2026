"""
Effects Agent — suggest effect and transition parameters.
"""
from __future__ import annotations
from models.timeline import Scene, Effect
from services.openai_service import call_gpt4o

SYSTEM_PROMPT = """You are the Effects Agent for StoryHack.
Suggest visual effect parameters for a scene.
Output ONLY valid JSON:
{
  "effect_parameters": {
    "effect_type": "zoom|pan|blur|brightness|contrast|grayscale|vignette",
    "start_time": float,
    "end_time": float,
    "direction": "in|out|left|right or null",
    "from_value": float_or_null,
    "to_value": float_or_null,
    "intensity": float
  },
  "confidence": 0.0_to_1.0,
  "source_reference": "user_instruction"
}
Rules:
- effect start_time and end_time must be within the scene's start_time and end_time.
- Reject out-of-bounds with error code EFFECT_OUT_OF_SCENE_BOUNDS.
"""


async def suggest_effect_params(scene: dict, effect_type: str) -> dict:
    user_prompt = f"""Effect type: {effect_type}
Scene context: {scene}
Suggest effect parameters."""
    return await call_gpt4o(SYSTEM_PROMPT, user_prompt)


def validate_effect_bounds(effect_start: float, effect_end: float, scene_start: float, scene_end: float) -> bool:
    return effect_start >= scene_start and effect_end <= scene_end
