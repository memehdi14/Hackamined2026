"""
Manuscript Agent — Stage 1
Splits raw manuscript text into titled sections.

HITL gate: sections are returned to the user for review before Stage 2 runs.
Users can: reorder, merge, split, rename, delete, or edit any section.
"""
from __future__ import annotations
import json
from typing import List

from models.manuscript import ManuscriptSection
from services.openai_service import call_gpt4o

_SYSTEM_PROMPT = """You are the Manuscript Sectioning Agent for StoryHack.
Your job: split the provided manuscript text into logical, well-titled sections
suitable for a short educational or explainer video.

Rules:
1. Each section must have a clear, concise title (≤ 8 words).
2. Preserve all original text — do NOT paraphrase or omit anything.
3. Sections should be roughly equal in length (aim for 3–10 sections total).
4. If the text already has headings, respect them; otherwise infer natural breaks.
5. Output ONLY valid JSON — an array of section objects, nothing else.

Output schema:
[
  {
    "order": 0,
    "title": "string",
    "content": "verbatim text for this section"
  },
  ...
]
"""


async def run_manuscript_agent(manuscript_text: str) -> List[ManuscriptSection]:
    """
    Splits manuscript_text into ManuscriptSection objects.
    Returns list ready for HITL review.
    """
    word_count_total = len(manuscript_text.split())
    user_prompt = (
        f"Total words: {word_count_total}\n\n"
        f"Manuscript:\n{manuscript_text[:12000]}"  # cap to ~12k chars for context budget
    )

    raw = await call_gpt4o(_SYSTEM_PROMPT, user_prompt, json_mode=False)

    # call_gpt4o returns a dict; for array responses we wrap with json_mode=False
    # so we get the raw string back — re-parse it
    if isinstance(raw, dict):
        # Shouldn't happen for array output — try extracting "sections" key if present
        items = raw.get("sections", [])
    else:
        items = raw  # type: ignore

    sections: List[ManuscriptSection] = []
    for item in items:
        content = item.get("content", "")
        sections.append(
            ManuscriptSection(
                order=item.get("order", len(sections)),
                title=item.get("title", f"Section {len(sections) + 1}"),
                content=content,
                word_count=len(content.split()),
                approved=False,
            )
        )

    return sections


async def run_manuscript_agent_safe(manuscript_text: str) -> List[ManuscriptSection]:
    """
    Wrapper that calls run_manuscript_agent, falling back to json_mode=True
    with an object wrapper if the plain-text parse fails.
    """
    try:
        return await run_manuscript_agent(manuscript_text)
    except Exception:
        pass

    # Fallback: json_mode=True with wrapper object
    system = _SYSTEM_PROMPT + '\n\nWrap your array in: {"sections": [...]}'
    word_count_total = len(manuscript_text.split())
    user_prompt = (
        f"Total words: {word_count_total}\n\nManuscript:\n{manuscript_text[:12000]}"
    )
    raw = await call_gpt4o(system, user_prompt, json_mode=True)
    items = raw.get("sections", [])
    sections: List[ManuscriptSection] = []
    for item in items:
        content = item.get("content", "")
        sections.append(
            ManuscriptSection(
                order=item.get("order", len(sections)),
                title=item.get("title", f"Section {len(sections) + 1}"),
                content=content,
                word_count=len(content.split()),
            )
        )
    return sections
