"""Command and timeline validators."""
from __future__ import annotations
from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from models.timeline import Timeline
    from models.commands import EditCommand


def validate_command(command: "EditCommand", timeline: "Timeline") -> List[str]:
    """
    Validate a single edit command against the current timeline.
    Returns a list of error strings (empty = valid).

    We are lenient here — the Timeline Agent handlers will do their own lookup
    and return specific errors. Validation only blocks truly impossible commands.
    """
    errors: List[str] = []

    if command.command_type in ("delete_text", "replace_text", "move_text", "style_text"):
        found = any(
            t.text_id == command.target_id
            for s in timeline.scenes
            for t in s.text_overlays
        )
        if not found:
            errors.append(f"TEXT_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type in ("replace_image", "delete_image", "resize_image"):
        found = any(
            img.image_id == command.target_id
            for s in timeline.scenes
            for img in s.image_overlays
        )
        if not found:
            errors.append(f"IMAGE_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type in ("replace_audio", "delete_audio", "set_audio_volume"):
        found = any(
            a.audio_id == command.target_id
            for a in timeline.global_audio
        )
        if not found:
            errors.append(f"AUDIO_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type in ("trim", "set_clip_volume", "mute_clip", "trim_silence"):
        # Check for clip_id first, then fall back to scene_id (LLM sometimes sends scene_id)
        found_clip = any(
            c.clip_id == command.target_id
            for s in timeline.scenes
            for c in s.clips
        )
        found_scene = any(
            s.scene_id == command.target_id
            for s in timeline.scenes
        )
        if not found_clip and not found_scene:
            errors.append(f"CLIP_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type in ("add_text", "add_image", "add_zoom", "add_filter", "add_transition"):
        # target must be a scene_id
        found = any(s.scene_id == command.target_id for s in timeline.scenes)
        if not found and command.target_id != "timeline-root":
            errors.append(f"SCENE_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type == "add_audio":
        pass

    elif command.command_type == "add_scene":
        pass

    elif command.command_type == "replace_element":
        # target_id is a detected element_id within any scene
        found = any(
            e.element_id == command.target_id
            for s in timeline.scenes
            for e in (s.detected_elements or [])
        )
        if not found:
            errors.append(f"ELEMENT_ID_NOT_FOUND: {command.target_id}")

    elif command.command_type in ("delete_scene", "update_narration"):
        found = any(s.scene_id == command.target_id for s in timeline.scenes)
        if not found:
            errors.append(f"SCENE_ID_NOT_FOUND: {command.target_id}")

    # Unknown command types pass validation — the handler will reject them
    return errors
