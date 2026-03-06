"""
Audio Agent — validate and suggest parameters for audio tracks.
"""
from __future__ import annotations
from services.audio_service import detect_silence
from services.openai_service import call_gpt4o

SYSTEM_PROMPT = """You are the Audio Agent for StoryHack.
Suggest audio track parameters for a scene.
Output ONLY valid JSON:
{
  "volume": float,
  "fade_in": float,
  "fade_out": float,
  "confidence": 0.0_to_1.0,
  "source_reference": "audio_analysis"
}
"""


async def suggest_audio_params(scene: dict) -> dict:
    user_prompt = f"Scene context: {scene}\nSuggest volume and fade parameters for audio."
    return await call_gpt4o(SYSTEM_PROMPT, user_prompt)


def analyze_silence(audio_path: str) -> list:
    """Detect silence regions using FFmpeg (read-only)."""
    return detect_silence(audio_path)


def validate_audio_file(file_path: str) -> bool:
    from pathlib import Path
    p = Path(file_path)
    return p.exists() and p.suffix.lower() in {".mp3", ".wav", ".aac"}
