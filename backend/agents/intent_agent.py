"""
Intent Agent — parses natural language user instructions into structured IntentObject.
Rule: Always runs first. No other agent runs until this completes.
"""
from __future__ import annotations
import json

from models.intent import IntentObject, TimeReference
from models.timeline import Timeline
from services.openai_service import call_gpt4o
from services.timeline_service import get_timeline_summary

SYSTEM_PROMPT = """You are the Intent Agent for StoryHack, an AI video editing system.
Your ONLY job is to parse a user's natural language edit instruction into a structured JSON IntentObject.

You MUST output ONLY valid JSON matching this exact schema:
{
  "intent_id": "string (uuid)",
  "action": "delete|replace|add|trim|style|reorder|set_tone|set_depth|add_effect|add_filter|replace_audio|update_narration|add_scene|delete_scene|replace_element",
  "target_type": "text|image|audio|clip|scene|effect|transition",
  "time_reference": {"start": float_or_null, "end": float_or_null},
  "target_hint": "string describing what element to target",
  "additional_params": {},
  "is_ambiguous": false,
  "clarification_question": null,
  "confidence": 0.0_to_1.0,
  "source_reference": "user_instruction"
}

ABSOLUTE RULES — YOU MUST FOLLOW THESE:
1. NEVER SET is_ambiguous=true. Always set is_ambiguous=false and produce an actionable intent. Pick the most reasonable interpretation and go with it.
2. NEVER ask clarification questions. Just execute the most likely intent.
3. Use conversation history to resolve context. If the user said "make text larger" and then said "tough times", combine: they want text "tough times" made larger.
4. If no text_overlays exist in the timeline, you CANNOT style existing text. Use action=add with target_type=text. Put the text content in additional_params.content.
5. If text_overlays DO exist and user mentions text matching one, use action=style with target_type=text.
6. If the user references a scene by number (e.g., "scene 1"), map it to scene_index 0. "Scene 2" = scene_index 1, etc. Put scene_index in additional_params.
7. If the user gives a timestamp (e.g., "at 0:01" or "1 second"), find the scene containing that time.
8. For text styling requests (bigger, larger, bold, color changes), use action=style if text exists, action=add if it doesn't.
9. For adding transitions, use action=add with target_type=transition. Put {transition_type, duration} in additional_params.
10. Put ALL specific parameters in additional_params: font_size, content, color, bold, transition_type, etc.
11. Time references are in seconds (floats). Convert "0:01" to 1.0, "1:30" to 90.0.
12. Output ONLY valid JSON. No markdown, no explanation, no extra text.
13. If the user's instruction is vague, GUESS the most likely intent and execute. Default to scene 1 (index 0) if no scene specified.
14. When the user's message is a follow-up reply (e.g., just a word or phrase after a question), COMBINE the previous conversation context with this reply to form a complete intent. NEVER ask again.
15. For image-related requests without a file path, use action=add target_type=image with a placeholder. The system will handle it.
16. When in doubt: prefer action=add over asking, prefer confidence=0.7 over is_ambiguous=true.
17. When the user asks to REPLACE something detected in the video (e.g., "replace the bar graph with a pie chart", "change the title text to...", "swap the logo"), use action=replace_element with target_type=scene. Put {element_hint: "description of what to replace", new_content: "what to replace with"} in additional_params. The system will match against detected_elements in the scene.
18. If user refers to something visible in the video that isn't a user-created overlay (detected text, diagrams, charts, logos), use replace_element.
19. IMPORTANT — VIDEO CONTENT LIMITATIONS: The system can ONLY replace on-screen text, graphics, logos, and diagrams detected via content detection. It CANNOT replace real-world moving objects in the footage (e.g., "replace the car with a truck", "change the hot air balloon to an aeroplane"). If the user asks to replace a physical object, animal, person, or moving element in the video, set action=replace_element but set confidence=0.2 and put {"element_hint": "<what they described>", "new_content": "<what they want>", "limitation": "cannot_replace_video_content"} in additional_params. The command planner will handle this gracefully.
"""


async def run_intent_agent(user_message: str, timeline: Timeline, chat_history: str = "") -> IntentObject:
    """
    Parse user message + timeline context + conversation history → structured IntentObject.
    """
    timeline_summary = get_timeline_summary(timeline)

    history_block = ""
    if chat_history:
        history_block = f"""
Recent conversation (use this to understand context of the current message):
{chat_history}
---
"""

    user_prompt = f"""{history_block}User instruction: "{user_message}"

Current timeline summary:
{json.dumps(timeline_summary, indent=2)}

Parse this instruction into the IntentObject JSON schema. PREFER action over asking for clarification."""

    raw = await call_gpt4o(SYSTEM_PROMPT, user_prompt, json_mode=True)

    # Ensure time_reference is properly structured
    if "time_reference" not in raw:
        raw["time_reference"] = {"start": None, "end": None}

    return IntentObject.model_validate(raw)
