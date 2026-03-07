"""
Timeline Agent — the ONLY component that mutates timeline.json.
No LLM calls. Pure deterministic logic.
"""
from __future__ import annotations
from typing import List, Tuple
from datetime import datetime, timezone
import uuid

from models.timeline import (
    Timeline, Scene, TextOverlay, ImageOverlay,
    AudioTrack, Effect, Clip, TimelineVersion
)
from models.commands import CommandBatch, EditCommand
from utils.validators import validate_command
from utils.id_generator import new_id


def apply_command_batch(batch: CommandBatch, timeline: Timeline) -> Tuple[Timeline, List[str]]:
    """
    Apply an approved CommandBatch to the timeline.
    Returns (updated_timeline, list_of_errors).
    On any error, the timeline is NOT mutated.
    """
    errors: List[str] = []

    # Validate all commands first
    for cmd in batch.commands:
        errs = validate_command(cmd, timeline)
        errors.extend(errs)

    if errors:
        return timeline, errors

    # Apply each command
    import copy
    tl = copy.deepcopy(timeline)
    applied: List[dict] = []
    affected_scenes: List[str] = []

    for cmd in batch.commands:
        try:
            scene_ids, err = apply_single_command(cmd, tl)
        except Exception as exc:
            err = f"COMMAND_EXCEPTION ({cmd.command_type}): {exc}"
            scene_ids = []
        if err:
            return timeline, [err]
        affected_scenes.extend(scene_ids)
        applied.append(cmd.model_dump())

    # Increment version
    tl.version += 1
    tl.updated_at = datetime.now(timezone.utc).isoformat()

    # Recalculate durations BEFORE saving snapshot so history has correct values
    tl = recalculate_scene_times(tl)

    # Save history entry (snapshot now has correct durations).
    # Exclude timeline_history from snapshot to prevent quadratic file bloat.
    snapshot_data = tl.model_dump(by_alias=False)
    snapshot_data.pop("timeline_history", None)
    tl.timeline_history.append(TimelineVersion(
        version=tl.version,
        timestamp=tl.updated_at,
        changed_by="timeline_agent",
        commands_applied=applied,
        snapshot=snapshot_data,
    ))

    # Cap history to last 50 entries to prevent unbounded growth
    MAX_HISTORY = 50
    if len(tl.timeline_history) > MAX_HISTORY:
        tl.timeline_history = tl.timeline_history[-MAX_HISTORY:]

    return tl, []


def apply_single_command(cmd: EditCommand, timeline: Timeline) -> Tuple[List[str], str]:
    """
    Apply one command. Returns (affected_scene_ids, error_string).
    error_string is empty on success.
    """
    handlers = {
        "delete_text": handle_delete_text,
        "add_text": handle_add_text,
        "replace_text": handle_replace_text,
        "move_text": handle_move_text,
        "style_text": handle_style_text,
        "replace_image": handle_replace_image,
        "add_image": handle_add_image,
        "delete_image": handle_delete_image,
        "resize_image": handle_resize_image,
        "replace_audio": handle_replace_audio,
        "add_audio": handle_add_audio,
        "delete_audio": handle_delete_audio,
        "set_audio_volume": handle_set_audio_volume,
        "trim": handle_trim,
        "set_clip_volume": handle_set_clip_volume,
        "mute_clip": handle_mute_clip,
        "trim_silence": handle_trim_silence,
        "add_zoom": handle_add_zoom,
        "add_filter": handle_add_filter,
        # Detected element replacement
        "replace_element": handle_replace_element,
        # Scene-level
        "add_scene": handle_add_scene,
        "delete_scene": handle_delete_scene,
        "update_narration": handle_update_narration,
        "add_transition": handle_add_transition,
    }
    handler = handlers.get(cmd.command_type)
    if not handler:
        return [], f"UNKNOWN_COMMAND_TYPE: {cmd.command_type}"
    return handler(cmd, timeline)


# ─────────────────────────────────────────────────────────────────────────────
# TEXT HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_delete_text(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for i, t in enumerate(scene.text_overlays):
            if t.text_id == cmd.target_id:
                scene.text_overlays.pop(i)
                return [scene.scene_id], ""
    return [], f"TEXT_ID_NOT_FOUND: {cmd.target_id}"


def handle_add_text(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    p = cmd.parameters
    overlay = TextOverlay(
        text_id=new_id(),
        content=p.get("content", ""),
        start_time=float(p.get("start_time", scene.start_time)),
        end_time=float(p.get("end_time", scene.end_time)),
        source_reference=cmd.source_reference,
    )
    if "position" in p:
        from models.timeline import Position
        overlay.position = Position(**p["position"])
    if "style" in p:
        from models.timeline import TextStyle
        overlay.style = TextStyle(**{**overlay.style.model_dump(), **p["style"]})
    if "animation" in p:
        overlay.animation = p["animation"]
    scene.text_overlays.append(overlay)
    return [scene.scene_id], ""


def handle_replace_text(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for t in scene.text_overlays:
            if t.text_id == cmd.target_id:
                t.content = cmd.parameters.get("new_content", t.content)
                return [scene.scene_id], ""
    return [], f"TEXT_ID_NOT_FOUND: {cmd.target_id}"


def handle_move_text(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for t in scene.text_overlays:
            if t.text_id == cmd.target_id:
                if "new_start_time" in cmd.parameters:
                    t.start_time = float(cmd.parameters["new_start_time"])
                if "new_end_time" in cmd.parameters:
                    t.end_time = float(cmd.parameters["new_end_time"])
                return [scene.scene_id], ""
    return [], f"TEXT_ID_NOT_FOUND: {cmd.target_id}"


def handle_style_text(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for t in scene.text_overlays:
            if t.text_id == cmd.target_id:
                style_updates = cmd.parameters.get("style", {})
                current = t.style.model_dump()
                current.update(style_updates)
                from models.timeline import TextStyle
                t.style = TextStyle(**current)
                return [scene.scene_id], ""
    return [], f"TEXT_ID_NOT_FOUND: {cmd.target_id}"


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_replace_image(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for img in scene.image_overlays:
            if img.image_id == cmd.target_id:
                img.file_path = cmd.parameters.get("new_file_path", img.file_path)
                return [scene.scene_id], ""
    return [], f"IMAGE_ID_NOT_FOUND: {cmd.target_id}"


def handle_add_image(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    p = cmd.parameters
    overlay = ImageOverlay(
        image_id=new_id(),
        file_path=p.get("file_path", ""),
        start_time=float(p.get("start_time", scene.start_time)),
        end_time=float(p.get("end_time", scene.end_time)),
        opacity=float(p.get("opacity", 1.0)),
        source_reference=cmd.source_reference,
    )
    if "position" in p:
        from models.timeline import Position
        overlay.position = Position(**p["position"])
    if "size" in p:
        from models.timeline import Size
        overlay.size = Size(**p["size"])
    scene.image_overlays.append(overlay)
    return [scene.scene_id], ""


def handle_delete_image(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for i, img in enumerate(scene.image_overlays):
            if img.image_id == cmd.target_id:
                scene.image_overlays.pop(i)
                return [scene.scene_id], ""
    return [], f"IMAGE_ID_NOT_FOUND: {cmd.target_id}"


def handle_resize_image(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for img in scene.image_overlays:
            if img.image_id == cmd.target_id:
                if "size" in cmd.parameters:
                    from models.timeline import Size
                    img.size = Size(**cmd.parameters["size"])
                if "position" in cmd.parameters:
                    from models.timeline import Position
                    img.position = Position(**cmd.parameters["position"])
                return [scene.scene_id], ""
    return [], f"IMAGE_ID_NOT_FOUND: {cmd.target_id}"


# ─────────────────────────────────────────────────────────────────────────────
# AUDIO HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_replace_audio(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for a in tl.global_audio:
        if a.audio_id == cmd.target_id:
            a.file_path = cmd.parameters.get("new_file_path", a.file_path)
            return [], ""
    return [], f"AUDIO_ID_NOT_FOUND: {cmd.target_id}"


def handle_add_audio(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    p = cmd.parameters
    track = AudioTrack(
        audio_id=new_id(),
        file_path=p.get("file_path", ""),
        start_time=float(p.get("start_time", 0.0)),
        end_time=float(p.get("end_time", tl.total_duration)),
        volume=float(p.get("volume", 0.8)),
        fade_in=float(p.get("fade_in", 0.0)),
        fade_out=float(p.get("fade_out", 0.0)),
        loop=bool(p.get("loop", False)),
        audio_type=p.get("audio_type", "voiceover"),
    )
    tl.global_audio.append(track)
    return [], ""


def handle_delete_audio(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for i, a in enumerate(tl.global_audio):
        if a.audio_id == cmd.target_id:
            tl.global_audio.pop(i)
            return [], ""
    return [], f"AUDIO_ID_NOT_FOUND: {cmd.target_id}"


def handle_set_audio_volume(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for a in tl.global_audio:
        if a.audio_id == cmd.target_id:
            a.volume = float(cmd.parameters.get("volume", a.volume))
            return [], ""
    return [], f"AUDIO_ID_NOT_FOUND: {cmd.target_id}"


# ─────────────────────────────────────────────────────────────────────────────
# CLIP HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_trim(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for c in scene.clips:
            if c.clip_id == cmd.target_id:
                if "new_source_start" in cmd.parameters:
                    c.source_start = float(cmd.parameters["new_source_start"])
                if "new_source_end" in cmd.parameters:
                    c.source_end = float(cmd.parameters["new_source_end"])
                return [scene.scene_id], ""
    # Fallback: if target_id is a scene_id, trim the first clip in that scene
    for scene in tl.scenes:
        if scene.scene_id == cmd.target_id and scene.clips:
            c = scene.clips[0]
            if "new_source_start" in cmd.parameters:
                c.source_start = float(cmd.parameters["new_source_start"])
            if "new_source_end" in cmd.parameters:
                c.source_end = float(cmd.parameters["new_source_end"])
            return [scene.scene_id], ""
    return [], f"CLIP_ID_NOT_FOUND: {cmd.target_id}"


def handle_set_clip_volume(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for c in scene.clips:
            if c.clip_id == cmd.target_id:
                c.volume = float(cmd.parameters.get("volume", c.volume))
                return [scene.scene_id], ""
    # Fallback: scene_id → first clip
    for scene in tl.scenes:
        if scene.scene_id == cmd.target_id and scene.clips:
            scene.clips[0].volume = float(cmd.parameters.get("volume", scene.clips[0].volume))
            return [scene.scene_id], ""
    return [], f"CLIP_ID_NOT_FOUND: {cmd.target_id}"


def handle_mute_clip(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for scene in tl.scenes:
        for c in scene.clips:
            if c.clip_id == cmd.target_id:
                c.muted = True
                return [scene.scene_id], ""
    # Fallback: scene_id → first clip
    for scene in tl.scenes:
        if scene.scene_id == cmd.target_id and scene.clips:
            scene.clips[0].muted = True
            return [scene.scene_id], ""
    return [], f"CLIP_ID_NOT_FOUND: {cmd.target_id}"


def handle_trim_silence(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    """Trim a silence region from a clip.

    The silence region [silence_start, silence_end] (in source-file seconds)
    is removed.  Content before and after the silence is kept.
    The clip's effective duration shrinks by (silence_end - silence_start).
    """
    for scene in tl.scenes:
        for c in scene.clips:
            if c.clip_id == cmd.target_id:
                silence_start = float(cmd.parameters.get("silence_start", c.source_start))
                silence_end = float(cmd.parameters.get("silence_end", c.source_end))

                # Clamp to clip bounds
                silence_start = max(silence_start, c.source_start)
                silence_end = min(silence_end, c.source_end)

                if silence_end <= silence_start:
                    return [scene.scene_id], ""  # nothing to trim

                removed = silence_end - silence_start

                # Shrink source_end (MoviePy will handle the actual cut)
                c.source_end = round(c.source_end - removed, 6)

                # Adjust timeline end to match the shorter clip
                c.timeline_end = round(c.timeline_end - removed, 6)

                # Also adjust the parent scene's end time
                scene.end_time = round(scene.end_time - removed, 6)
                scene.duration = round(scene.end_time - scene.start_time, 6)

                return [scene.scene_id], ""
    return [], f"CLIP_ID_NOT_FOUND: {cmd.target_id}"


# ─────────────────────────────────────────────────────────────────────────────
# EFFECT HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_add_zoom(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    p = cmd.parameters
    effect = Effect(
        effect_id=new_id(),
        effect_type="zoom",
        start_time=float(p.get("start_time", scene.start_time)),
        end_time=float(p.get("end_time", scene.end_time)),
    )
    from models.timeline import EffectParameters
    effect.parameters = EffectParameters(
        intensity=float(p.get("intensity", 0.3)),
        direction=p.get("direction", "in"),
        from_value=float(p.get("from_value", 1.0)),
        to_value=float(p.get("to_value", 1.3)),
    )
    scene.effects.append(effect)
    return [scene.scene_id], ""


def handle_add_filter(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    p = cmd.parameters
    filter_name = p.get("filter_type", p.get("filter_name", "grayscale"))
    valid_filters = {"zoom", "pan", "blur", "brightness", "contrast", "grayscale", "vignette", "sepia", "vintage", "warm", "cool"}
    if filter_name not in valid_filters:
        return [], f"INVALID_FILTER: {filter_name}"
    effect = Effect(
        effect_id=new_id(),
        effect_type=filter_name,
        start_time=float(p.get("start_time", scene.start_time)),
        end_time=float(p.get("end_time", scene.end_time)),
    )
    from models.timeline import EffectParameters
    effect.parameters = EffectParameters(intensity=float(p.get("intensity", 1.0)))
    scene.effects.append(effect)
    return [scene.scene_id], ""


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _find_scene(tl: Timeline, scene_id: str):
    for s in tl.scenes:
        if s.scene_id == scene_id:
            return s
    return None


# ─────────────────────────────────────────────────────────────────────────────
# SCENE HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def handle_add_scene(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    p = cmd.parameters
    duration = float(p.get("duration", 10.0))
    # Place after the last scene
    start = round(max((s.end_time for s in tl.scenes), default=0.0), 6)
    end = round(start + duration, 6)
    scene_index = len(tl.scenes)
    source_file = p.get("source_file", tl.source_document)

    new_scene = Scene(
        scene_id=new_id(),
        scene_index=scene_index,
        label=p.get("label", f"Scene {scene_index + 1}"),
        status="draft",
        start_time=start,
        end_time=end,
        duration=duration,
        source_reference=cmd.source_reference,
        narration_script=p.get("narration_script", ""),
        visual_type=p.get("visual_type", "video_clip"),
        tone=p.get("tone", "conversational"),
        depth_level=p.get("depth_level", "intermediate"),
    )

    # Attach source clip if a file is available
    if source_file:
        from models.timeline import Clip
        clip_start = float(p.get("clip_start", 0.0))
        clip_end = float(p.get("clip_end", duration))
        new_scene.clips.append(Clip(
            source_file=source_file,
            source_start=clip_start,
            source_end=clip_end,
            timeline_start=start,
            timeline_end=end,
        ))

    tl.scenes.append(new_scene)
    return [new_scene.scene_id], ""


def handle_delete_scene(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    for i, s in enumerate(tl.scenes):
        if s.scene_id == cmd.target_id:
            tl.scenes.pop(i)
            # Re-index remaining scenes
            for j, sc in enumerate(tl.scenes):
                sc.scene_index = j
            return [cmd.target_id], ""
    return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"


def handle_update_narration(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    scene.narration_script = cmd.parameters.get("narration", cmd.parameters.get("narration_script", scene.narration_script))
    if "label" in cmd.parameters:
        scene.label = cmd.parameters["label"]
    return [scene.scene_id], ""


def handle_add_transition(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    scene = _find_scene(tl, cmd.target_id)
    if not scene:
        return [], f"SCENE_ID_NOT_FOUND: {cmd.target_id}"
    p = cmd.parameters
    from models.timeline import TransitionObject
    trans_type = p.get("transition_type", "fade")
    duration = float(p.get("duration", 0.5))
    position = p.get("position", "in")  # "in" or "out"
    trans = TransitionObject(transition_type=trans_type, duration=duration)
    if position == "out":
        scene.transitions.out_transition = trans
    else:
        scene.transitions.in_transition = trans
    return [scene.scene_id], ""


def handle_replace_element(cmd: EditCommand, tl: Timeline) -> Tuple[List[str], str]:
    """Replace a detected element (text/diagram/logo/object) with new content.
    
    For text elements: creates a text overlay masking the original.
    For diagrams/logos/objects: creates an image overlay placeholder or text description.
    The detected element is marked as replaced.
    """
    # Find the detected element by element_id (target_id)
    for scene in tl.scenes:
        for elem in (scene.detected_elements or []):
            if elem.element_id == cmd.target_id:
                p = cmd.parameters
                new_content = p.get("new_content", p.get("content", ""))
                replacement_type = p.get("replacement_type", elem.element_type)

                # Map position description to normalized coordinates
                pos_map = {
                    "top-left": (0.2, 0.15), "top": (0.5, 0.1), "top-right": (0.8, 0.15),
                    "center-left": (0.2, 0.5), "center": (0.5, 0.5), "center-right": (0.8, 0.5),
                    "bottom-left": (0.2, 0.85), "bottom": (0.5, 0.9), "bottom-right": (0.8, 0.85),
                    "left": (0.2, 0.5), "right": (0.8, 0.5),
                }
                px, py = pos_map.get(elem.position, (0.5, 0.5))

                # If available, bbox center is a better anchor than coarse position labels.
                bbox_w = elem.bbox_width if elem.bbox_width and elem.bbox_width > 0 else None
                bbox_h = elem.bbox_height if elem.bbox_height and elem.bbox_height > 0 else None
                if (
                    elem.bbox_x is not None and elem.bbox_y is not None
                    and bbox_w is not None and bbox_h is not None
                ):
                    px = float(max(0.0, min(1.0, elem.bbox_x + bbox_w / 2.0)))
                    py = float(max(0.0, min(1.0, elem.bbox_y + bbox_h / 2.0)))

                if replacement_type in ("text", "logo") or elem.element_type == "text":
                    # Create a text overlay to replace the detected text
                    from models.timeline import Position, TextStyle
                    font_size = int(p.get("font_size", 48))
                    old_len = max(1, len((elem.content or "").strip()))
                    new_len = max(1, len((new_content or "").strip()))
                    inferred_width_mult = min(1.6, max(1.08, (old_len / new_len) * 1.08))
                    default_max_ratio = 0.45 if "center" in (elem.position or "") else 0.6
                    if bbox_w is not None:
                        default_max_ratio = max(0.25, min(0.9, bbox_w * 1.25))
                    overlay = TextOverlay(
                        text_id=new_id(),
                        content=new_content or f"[Replaced: {elem.content}]",
                        start_time=scene.start_time,
                        end_time=scene.end_time,
                        position=Position(x=float(p.get("x", px)), y=float(p.get("y", py))),
                        source_reference="replaced_element",
                        animation=p.get("animation", "fade_in"),
                    )
                    if "style" in p:
                        overlay.style = TextStyle(**{**overlay.style.model_dump(), **p["style"]})
                    else:
                        overlay.style = TextStyle(
                            font_size=font_size,
                            font_family=p.get("font_family", "Poppins"),
                            color=p.get("color", "#FFFFFF"),
                            background_color=p.get("background_color", "#101018"),
                            background_padding=int(p.get("background_padding", max(8, int(font_size * 0.18)))),
                            background_width_multiplier=float(p.get("background_width_multiplier", inferred_width_mult)),
                            background_max_width_ratio=float(p.get("background_max_width_ratio", default_max_ratio)),
                            background_opacity=float(p.get("background_opacity", 0.9)),
                            background_min_width_ratio=float(p.get("background_min_width_ratio", (bbox_w * 1.08) if bbox_w is not None else 0.0)),
                            background_min_height_ratio=float(p.get("background_min_height_ratio", (bbox_h * 1.12) if bbox_h is not None else 0.0)),
                            bold=True,
                        )
                    # Ensure replacement text actually covers the original region by default.
                    if (overlay.style.background_color or "").strip().lower() == "transparent":
                        overlay.style.background_color = p.get("background_color", "#101018")
                    overlay.style.background_padding = int(
                        p.get("background_padding", max(8, int(overlay.style.font_size * 0.18)))
                    )
                    overlay.style.background_width_multiplier = float(
                        p.get(
                            "background_width_multiplier",
                            max(inferred_width_mult, overlay.style.background_width_multiplier),
                        )
                    )
                    overlay.style.background_max_width_ratio = float(
                        p.get("background_max_width_ratio", max(0.35, min(0.8, overlay.style.background_max_width_ratio)))
                    )
                    overlay.style.background_opacity = float(
                        p.get("background_opacity", max(0.55, min(1.0, overlay.style.background_opacity)))
                    )
                    overlay.style.background_min_width_ratio = float(
                        p.get("background_min_width_ratio", max(0.0, min(1.0, overlay.style.background_min_width_ratio)))
                    )
                    overlay.style.background_min_height_ratio = float(
                        p.get("background_min_height_ratio", max(0.0, min(1.0, overlay.style.background_min_height_ratio)))
                    )
                    scene.text_overlays.append(overlay)
                    elem.replaced = True
                    elem.replacement_overlay_id = overlay.text_id
                    elem.content = new_content or elem.content
                else:
                    # For diagram/object: create an image overlay if file_path given,
                    # otherwise create a text overlay as description placeholder
                    file_path = p.get("file_path", "")
                    if file_path:
                        from models.timeline import Position, Size
                        img_overlay = ImageOverlay(
                            image_id=new_id(),
                            file_path=file_path,
                            start_time=scene.start_time,
                            end_time=scene.end_time,
                            position=Position(x=float(p.get("x", px)), y=float(p.get("y", py))),
                            size=Size(
                                width=float(p.get("width", 0.4)),
                                height=float(p.get("height", 0.3)),
                            ),
                            source_reference="replaced_element",
                        )
                        scene.image_overlays.append(img_overlay)
                        elem.replaced = True
                        elem.replacement_overlay_id = img_overlay.image_id
                    else:
                        # Text placeholder describing the replacement
                        from models.timeline import Position, TextStyle
                        overlay = TextOverlay(
                            text_id=new_id(),
                            content=new_content or f"[{replacement_type}: replaces {elem.content}]",
                            start_time=scene.start_time,
                            end_time=scene.end_time,
                            position=Position(x=float(p.get("x", px)), y=float(p.get("y", py))),
                            source_reference="replaced_element",
                            animation="fade_in",
                        )
                        overlay.style = TextStyle(
                            font_size=int(p.get("font_size", 36)),
                            font_family=p.get("font_family", "Poppins"),
                            color=p.get("color", "#FFFFFF"),
                            bold=True,
                        )
                        scene.text_overlays.append(overlay)
                        elem.replaced = True
                        elem.replacement_overlay_id = overlay.text_id
                    elem.content = new_content or elem.content

                return [scene.scene_id], ""
    return [], f"ELEMENT_ID_NOT_FOUND: {cmd.target_id}"


def recalculate_scene_times(tl: Timeline) -> Timeline:
    """Recalculate scene durations from clip boundaries, then cascade start/end times."""
    running = 0.0
    for scene in tl.scenes:
        # Derive scene duration from its clips' source boundaries
        if scene.clips:
            clip_dur = max(
                round(c.source_end - c.source_start, 6) for c in scene.clips
            )
            scene.duration = clip_dur
        else:
            scene.duration = round(scene.end_time - scene.start_time, 6)

        scene.start_time = round(running, 6)
        scene.end_time = round(running + scene.duration, 6)

        # Keep clip timeline_start/timeline_end in sync
        for c in scene.clips:
            c.timeline_start = scene.start_time
            c.timeline_end = scene.end_time

        running = scene.end_time

    tl.total_duration = round(running, 6) if tl.scenes else 0.0
    return tl
