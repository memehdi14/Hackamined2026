"""
Summary Agent — Stage 2
Produces a 2–4 sentence summary + key bullet points for each approved section.

HITL gate: all summaries returned before any scene blueprint is created.
Users can edit summary text, add/remove key points, adjust duration & tone.
"""
from __future__ import annotations
from typing import List

from models.manuscript import ManuscriptSection, SectionSummary
from services.openai_service import call_gpt4o

_SYSTEM_PROMPT = """You are the Summary Agent for StoryHack.
Given a single section of a manuscript, produce:
1. A 2–4 sentence narrative summary suitable as a video scene's narration anchor.
2. 3–5 short key-point bullets (≤ 10 words each) for on-screen text overlays.
3. A suggested scene duration in seconds (8–30s based on complexity).
4. tone: one of "technical" | "conversational" | "formal" | "beginner"
5. depth: one of "expert" | "intermediate" | "beginner"

Output ONLY valid JSON:
{
  "summary": "string",
  "key_points": ["string", ...],
  "suggested_duration": float,
  "tone": "technical|conversational|formal|beginner",
  "depth": "expert|intermediate|beginner"
}
"""


async def run_summary_agent(section: ManuscriptSection) -> SectionSummary:
    """Summarise a single section."""
    user_prompt = (
        f'Section title: "{section.title}"\n'
        f"Word count: {section.word_count}\n\n"
        f"Content:\n{section.content[:4000]}"
    )
    raw = await call_gpt4o(_SYSTEM_PROMPT, user_prompt, json_mode=True)

    return SectionSummary(
        section_id=section.section_id,
        section_title=section.title,
        summary=raw.get("summary", ""),
        key_points=raw.get("key_points", []),
        suggested_duration=float(raw.get("suggested_duration", 10.0)),
        tone=raw.get("tone", "conversational"),  # type: ignore[arg-type]
        depth=raw.get("depth", "intermediate"),  # type: ignore[arg-type]
        approved=False,
    )


async def run_summary_agent_batch(
    sections: List[ManuscriptSection],
) -> List[SectionSummary]:
    """
    Summarise all approved sections concurrently.
    Only processes sections marked approved=True.
    Returns summaries in section order.
    """
    import asyncio

    approved = [s for s in sections if s.approved]
    tasks = [run_summary_agent(s) for s in approved]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    summaries: List[SectionSummary] = []
    for section, result in zip(approved, results):
        if isinstance(result, Exception):
            # Graceful degradation — create a placeholder
            summaries.append(
                SectionSummary(
                    section_id=section.section_id,
                    section_title=section.title,
                    summary=f"[Auto-summary failed for '{section.title}'. Please edit manually.]",
                    key_points=[],
                    suggested_duration=10.0,
                    approved=False,
                )
            )
        else:
            summaries.append(result)  # type: ignore[arg-type]

    return summaries
