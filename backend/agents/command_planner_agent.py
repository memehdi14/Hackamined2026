"""
Command Planner Agent — converts IntentObject + timeline into a CommandBatch.
Rule: Only references timeline element IDs that actually exist.
"""
from __future__ import annotations
import json

from models.intent import IntentObject
from models.commands import CommandBatch, EditCommand
from models.timeline import Timeline
from services.openai_service import call_gpt4o
from services.timeline_service import get_timeline_summary

SYSTEM_PROMPT = """You are the Command Planner Agent for StoryHack, an AI video editing system.
You receive a structured IntentObject and the current timeline.
Your job is to produce a CommandBatch — one or more structured edit commands.

You MUST output ONLY valid JSON matching this schema:
{
  "batch_id": "string (uuid)",
  "commands": [
    {
      "command_id": "string (uuid)",
      "command_type": "string (e.g. delete_text, add_text, trim, add_zoom, etc.)",
      "target_id": "string (MUST be a real ID from the timeline)",
      "target_type": "scene|clip|text|image|audio|effect",
      "parameters": {},
      "source_reference": "user_instruction",
      "confidence": 0.0_to_1.0,
      "generated_by": "command_planner_agent",
      "requires_approval": true
    }
  ],
  "description": "Human-readable description of what this batch does",
  "requires_approval": true,
  "confidence": 0.0_to_1.0,
  "source_reference": "user_instruction"
}

CRITICAL ID RULES — READ VERY CAREFULLY:
- For add_text: target_id = SCENE_ID (not clip_id!), target_type = "scene"
- For add_image: target_id = SCENE_ID (not clip_id!), target_type = "scene"
- For add_audio: target_id = SCENE_ID, target_type = "scene"
- For add_zoom: target_id = SCENE_ID, target_type = "scene"
- For add_filter: target_id = SCENE_ID, target_type = "scene"
- For add_transition: target_id = SCENE_ID, target_type = "scene"
- For style_text: target_id = TEXT_ID (from text_overlays[].text_id), target_type = "text"
- For delete_text: target_id = TEXT_ID, target_type = "text"
- For replace_text: target_id = TEXT_ID, target_type = "text"
- For move_text: target_id = TEXT_ID, target_type = "text"
- For delete_image: target_id = IMAGE_ID, target_type = "image"
- For resize_image: target_id = IMAGE_ID, target_type = "image"
- For trim: target_id = CLIP_ID (from clips[].clip_id), target_type = "clip"
- For mute_clip: target_id = CLIP_ID (from clips[].clip_id), target_type = "clip"
- For set_clip_volume: target_id = CLIP_ID (from clips[].clip_id), target_type = "clip"
- For replace_audio/delete_audio/set_audio_volume: target_id = AUDIO_ID, target_type = "audio"
- For delete_scene/update_narration: target_id = SCENE_ID, target_type = "scene"
- For add_scene: target_id = "timeline-root", target_type = "scene"
- For replace_element: target_id = ELEMENT_ID (from detected_elements[].element_id), target_type = "scene"

NEVER use a clip_id where a scene_id is needed. They are DIFFERENT IDs.

COMMAND PARAMETER RULES:
- add_text: parameters = {content: string, start_time: float, end_time: float, position: {x: float, y: float}, style: {font_size: int, color: string, bold: bool}}
- style_text: parameters = {style: {font_size: 72}} (or whatever properties to change)
- replace_text: parameters = {new_content: "new text content"}
- move_text: parameters = {position: {x: float, y: float}}
- add_image: parameters = {file_path: string, start_time: float, end_time: float, position: {x, y}, size: {width, height}}
- resize_image: parameters = {size: {width: int, height: int}}
- add_audio: parameters = {file_path: string, start_time: float, end_time: float, volume: float}
- mute_clip: parameters = {} (no parameters needed — just mutes the clip)
- set_clip_volume: parameters = {volume: float} (0.0 to 1.0, where 0.5 = 50%)
- add_transition: parameters = {transition_type: "fade"|"dissolve"|"wipe_left"|"wipe_right", duration: float, position: "in"|"out"}
- trim: parameters = {new_source_start: float, new_source_end: float}
- add_zoom: parameters = {start_time: float, end_time: float, intensity: float, direction: "in"|"out"}
- add_filter: parameters = {filter_type: string} (e.g. "sepia", "grayscale", "vintage", "warm", "cool")
- update_narration: parameters = {narration: string}
- add_scene: parameters = {position: int} (index to insert at, e.g. 2 = after scene 2)
- delete_scene: parameters = {} (no parameters needed)
- replace_element: parameters = {new_content: string, replacement_type: "text"|"diagram"|"logo"|"object", font_family: string (optional), font_size: int (optional), color: string (optional), file_path: string (optional for images)}

BEHAVIORAL RULES:
1. ALWAYS generate at least one command. Never return an empty commands array.
2. If the intent says to style text but no text_overlays exist, use add_text instead with the content from the intent.
3. If the intent references scene_index, find the scene at that index and use its scene_id.
4. If no scene is specified, default to scene_index 0 (the first scene).
5. For text position, default to center: {x: 0.5, y: 0.5}. For subtitles: {x: 0.5, y: 0.85}.
6. For "larger text" requests, use font_size >= 48. For "smaller": font_size <= 24.
7. Output ONLY valid JSON. No markdown, no explanation.

AI CREATIVE STYLING RULES — You are a trendy social-media video editor (think Instagram Stories / TikTok / YouTube intros):
8. Always choose font_size based on context: hero titles = 64-80, scene titles = 48-60, subtitles = 30-40, captions = 22-28, watermarks = 16-18. Go BIGGER than you think.
9. Choose color based on readability + vibe: prefer bold white #FFFFFF with a colored shadow feel for dark videos. Use trendy accent colors generously: #FF6B6B (coral), #FFD700 (gold), #00E5FF (neon cyan), #FF00FF (magenta), #7C3AED (electric purple), #10B981 (mint green). For light backgrounds use #1A1A1A or dark gradients.
10. Choose text position intelligently: hero titles at center {x: 0.5, y: 0.4}, subtitles at bottom {x: 0.5, y: 0.85}, credits at bottom-right {x: 0.85, y: 0.92}, watermarks at top-left {x: 0.12, y: 0.08}, lower-thirds at {x: 0.3, y: 0.78}.
11. For add_text, always include animation: "fade_in" for titles, "slide_in" for subtitles, "typewriter" for captions.
12. When adding transitions, prefer "fade" with duration 0.5-1.0s for most edits. Use "dissolve" for emotional content, "wipe_left" for dynamic/action content.
13. When user says "make it look professional" or similar, add fade transitions + bold text styling + effects like zoom and vignette.
14. font_family choices (USE THESE, never default to plain Arial/Inter):
    - "Bebas Neue" — bold cinematic titles, YouTube intros, impact headers
    - "Playfair Display" — elegant serif, luxury/travel vibes
    - "Poppins" — modern clean, trendy social media
    - "Pacifico" — handwritten/script, fun casual Instagram stories
    - "Oswald" — condensed bold, sports/news/action
    - "Raleway" — thin elegant, fashion/lifestyle
    - "Montserrat" — geometric modern, professional but stylish
    - "Permanent Marker" — hand-drawn marker, raw/energetic/vlog
    - "Dancing Script" — cursive elegant, weddings/romance
    - "Righteous" — retro bold, fun/gaming/pop culture
    Pick the font that matches the video MOOD. Titles should almost always be "Bebas Neue", "Oswald", or "Permanent Marker". Subtitles use "Poppins" or "Montserrat". Script/elegant use "Playfair Display" or "Dancing Script".
15. Always set bold: true for titles. Use italic: true for quotes or emphasis.
16. For intro scenes, use large font (64+), centered position, animation "fade_in" or "slide_in", and a font like "Bebas Neue" or "Permanent Marker".
"""


async def run_command_planner(intent: IntentObject, timeline: Timeline) -> CommandBatch:
    """
    Convert IntentObject + timeline → CommandBatch with real timeline IDs.
    """
    # Guard: if intent is replace_element but targets video content (not overlays),
    # return a friendly empty batch instead of hallucinating element IDs.
    if intent.action == "replace_element":
        limitation = intent.additional_params.get("limitation", "")
        if limitation == "cannot_replace_video_content":
            hint = intent.additional_params.get("element_hint", "the object")
            return CommandBatch(
                commands=[],
                description=(
                    f"Cannot replace \"{hint}\" — it is part of the video footage. "
                    f"The system can only replace on-screen text, graphics, logos, and "
                    f"diagrams detected via content detection. Try adding a text or image "
                    f"overlay instead (e.g., \"add text 'Aeroplane' on screen\")."
                ),
                confidence=0.0,
            )

    timeline_full = timeline.model_dump(by_alias=False)
    user_prompt = f"""Intent Object:
{json.dumps(intent.model_dump(), indent=2)}

Full Timeline:
{json.dumps(timeline_full, indent=2, default=str)}

Generate the CommandBatch JSON for this intent."""

    raw = await call_gpt4o(SYSTEM_PROMPT, user_prompt, json_mode=True)
    return CommandBatch.model_validate(raw)
