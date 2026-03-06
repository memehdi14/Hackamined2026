"""
Scene Builder Agent — Stage 3
Converts an approved SectionSummary into a SceneBlueprint:
  • full narration script
  • on-screen text list
  • duration, tone
  • transition style
  • visual_approach: "images" or "direct_video"

HITL gate: all blueprints are returned before any asset generation starts.
Users can edit any field, toggle visual_approach, adjust duration.
"""
from __future__ import annotations
from typing import List

from models.manuscript import SectionSummary, SceneBlueprint
from services.openai_service import call_gpt4o

_SYSTEM_PROMPT = """You are the Scene Builder Agent for StoryHack.
Given a section summary, create a video scene blueprint.

Rules:
1. narration_script — full voiceover text (matches summary tone/depth). ~100–200 words.
2. on_screen_text — 3–6 short lines (≤ 8 words) to display as text overlays.
3. visual_approach — "images" (generate or find images and assemble as slideshow)
   OR "direct_video" (generate a single video clip via text-to-video AI).
   Prefer "images" for factual/technical content; "direct_video" for abstract/cinematic.
4. duration — seconds (float), use suggested_duration as base; adjust ±20%.
5. transition_in / transition_out — one of: cut | fade | dissolve | wipe_left | wipe_right

Output ONLY valid JSON:
{
  "narration_script": "string",
  "on_screen_text": ["string", ...],
  "visual_approach": "images|direct_video",
  "duration": float,
  "transition_in": "cut|fade|dissolve|wipe_left|wipe_right",
  "transition_out": "cut|fade|dissolve|wipe_left|wipe_right"
}
"""


async def run_scene_builder_agent(summary: SectionSummary) -> SceneBlueprint:
    """Build a SceneBlueprint from an approved summary."""
    user_prompt = (
        f'Section: "{summary.section_title}"\n'
        f"Summary: {summary.summary}\n"
        f"Key points: {', '.join(summary.key_points)}\n"
        f"Suggested duration: {summary.suggested_duration}s\n"
        f"Tone: {summary.tone}   Depth: {summary.depth}"
    )
    raw = await call_gpt4o(_SYSTEM_PROMPT, user_prompt, json_mode=True)

    return SceneBlueprint(
        section_id=summary.section_id,
        scene_title=summary.section_title,
        narration_script=raw.get("narration_script", summary.summary),
        on_screen_text=raw.get("on_screen_text", summary.key_points),
        visual_approach=raw.get("visual_approach", "images"),  # type: ignore[arg-type]
        duration=float(raw.get("duration", summary.suggested_duration)),
        transition_in=raw.get("transition_in", "fade"),  # type: ignore[arg-type]
        transition_out=raw.get("transition_out", "fade"),  # type: ignore[arg-type]
        approved=False,
    )


async def run_scene_builder_batch(
    summaries: List[SectionSummary],
) -> List[SceneBlueprint]:
    """Build blueprints for all approved summaries concurrently."""
    import asyncio

    approved = [s for s in summaries if s.approved]
    tasks = [run_scene_builder_agent(s) for s in approved]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    blueprints: List[SceneBlueprint] = []
    for summary, result in zip(approved, results):
        if isinstance(result, Exception):
            blueprints.append(
                SceneBlueprint(
                    section_id=summary.section_id,
                    scene_title=summary.section_title,
                    narration_script=summary.summary,
                    on_screen_text=summary.key_points,
                    visual_approach="images",
                    duration=summary.suggested_duration,
                    approved=False,
                )
            )
        else:
            blueprints.append(result)  # type: ignore[arg-type]

    return blueprints
