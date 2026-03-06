"""
Visual Strategy Agent — Stage 4
For each approved SceneBlueprint, generates:
  • If visual_approach == "images": a list of ImageAsset objects with DALL-E prompts
  • If visual_approach == "direct_video": a single VideoAsset with a text-to-video prompt

This agent only plans prompts. Actual generation is triggered separately so the user
can review / tweak every prompt before spending API credits.

HITL gate: user reviews/edits all prompts before generation is triggered.
"""
from __future__ import annotations
from typing import List

from models.manuscript import SceneBlueprint, SceneVisuals, ImageAsset, VideoAsset
from services.openai_service import call_gpt4o

_IMAGE_SYSTEM = """You are the Visual Strategy Agent for StoryHack.
Given a video scene blueprint, generate a list of image prompts for DALL-E.

Rules:
1. Produce 3–6 image prompts that visually support the narration chronologically.
2. Each prompt must be ≤ 100 words and highly descriptive (style, mood, composition).
3. Assign display_duration (seconds each image shows). Total must equal scene duration.
4. order starts at 0.

Output ONLY valid JSON:
{
  "images": [
    {"order": int, "prompt": "string", "display_duration": float},
    ...
  ]
}
"""

_VIDEO_SYSTEM = """You are the Visual Strategy Agent for StoryHack.
Given a video scene blueprint, generate a single text-to-video prompt.

Rules:
1. The prompt describes a 5–30 second video clip (match scene duration).
2. Include: subject, action, setting, style, camera movement, mood.
3. Keep it ≤ 150 words.

Output ONLY valid JSON:
{
  "prompt": "string"
}
"""


async def run_visual_strategy_agent(blueprint: SceneBlueprint) -> SceneVisuals:
    """Generate visual asset plan for a single blueprint."""
    ctx = (
        f'Scene: "{blueprint.scene_title}"\n'
        f"Narration: {blueprint.narration_script[:500]}\n"
        f"On-screen text: {', '.join(blueprint.on_screen_text)}\n"
        f"Duration: {blueprint.duration}s"
    )

    if blueprint.visual_approach == "images":
        raw = await call_gpt4o(_IMAGE_SYSTEM, ctx, json_mode=True)
        items = raw.get("images", [])
        image_assets = [
            ImageAsset(
                prompt=item.get("prompt", ""),
                display_duration=float(item.get("display_duration", blueprint.duration / max(len(items), 1))),
                order=int(item.get("order", i)),
            )
            for i, item in enumerate(items)
        ]
        return SceneVisuals(
            blueprint_id=blueprint.blueprint_id,
            section_id=blueprint.section_id,
            visual_approach="images",
            image_assets=image_assets,
            approved=False,
        )
    else:
        raw = await call_gpt4o(_VIDEO_SYSTEM, ctx, json_mode=True)
        video_asset = VideoAsset(prompt=raw.get("prompt", ""))
        return SceneVisuals(
            blueprint_id=blueprint.blueprint_id,
            section_id=blueprint.section_id,
            visual_approach="direct_video",
            video_asset=video_asset,
            approved=False,
        )


async def run_visual_strategy_batch(
    blueprints: List[SceneBlueprint],
) -> List[SceneVisuals]:
    """Plan visuals for all approved blueprints concurrently."""
    import asyncio

    approved = [b for b in blueprints if b.approved]
    tasks = [run_visual_strategy_agent(b) for b in approved]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    visuals: List[SceneVisuals] = []
    for bp, result in zip(approved, results):
        if isinstance(result, Exception):
            # Fallback: single image placeholder
            visuals.append(
                SceneVisuals(
                    blueprint_id=bp.blueprint_id,
                    section_id=bp.section_id,
                    visual_approach="images",
                    image_assets=[
                        ImageAsset(
                            prompt=f"[Prompt generation failed for '{bp.scene_title}'. Edit manually.]",
                            display_duration=bp.duration,
                            order=0,
                        )
                    ],
                    approved=False,
                )
            )
        else:
            visuals.append(result)  # type: ignore[arg-type]

    return visuals
