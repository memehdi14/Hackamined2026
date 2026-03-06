"""
Image Agent — suggest, validate, and parameterize image overlays.
"""
from __future__ import annotations
from pathlib import Path
from services.openai_service import call_gpt4o

SYSTEM_PROMPT = """You are the Image Agent for StoryHack.
Suggest image overlay parameters for a scene.
Output ONLY valid JSON:
{
  "suggested_file_path": "string",
  "position": {"x": float, "y": float},
  "size": {"width": float, "height": float},
  "opacity": float,
  "confidence": 0.0_to_1.0,
  "source_reference": "string"
}
"""


async def suggest_image_params(scene: dict, file_path: str) -> dict:
    user_prompt = f"""Scene context: {scene}
Image file: {file_path}
Suggest position, size, opacity for this image overlay."""
    return await call_gpt4o(SYSTEM_PROMPT, user_prompt)


def validate_image_file(file_path: str) -> bool:
    """Check if image file exists and has a supported format."""
    p = Path(file_path)
    if not p.exists():
        return False
    return p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
