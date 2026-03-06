"""
Render Service — MoviePy-based video rendering.
Called ONLY by Preview Agent and Render Agent.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import List, Optional

from models.timeline import Timeline, Scene, TextOverlay, ImageOverlay, AudioTrack, Effect


def _import_moviepy():
    """Lazy import of MoviePy to avoid loading at startup."""
    try:
        from moviepy.editor import (
            VideoFileClip, ImageClip, ColorClip, TextClip,
            CompositeVideoClip, concatenate_videoclips, AudioFileClip,
            CompositeAudioClip
        )
        return {
            "VideoFileClip": VideoFileClip,
            "ImageClip": ImageClip,
            "ColorClip": ColorClip,
            "TextClip": TextClip,
            "CompositeVideoClip": CompositeVideoClip,
            "concatenate_videoclips": concatenate_videoclips,
            "AudioFileClip": AudioFileClip,
            "CompositeAudioClip": CompositeAudioClip,
        }
    except ImportError as e:
        raise RuntimeError(f"MoviePy not available: {e}")


def build_base_clip(scene: Scene, resolution: tuple = (1920, 1080)):
    """Build the base VideoClip for a scene by concatenating all clips."""
    mp = _import_moviepy()
    duration = scene.duration

    valid_clips = [c for c in scene.clips if c.source_file]
    if not valid_clips:
        # No clips — generate solid black background
        return mp["ColorClip"](size=resolution, color=[0, 0, 0], duration=duration)

    sub_clips = []
    for clip_def in valid_clips:
        source = clip_def.source_file
        if not Path(source).exists():
            # Fallback: black frame instead of crashing the entire render
            import logging
            logging.warning(f"Missing clip file, substituting black: {source}")
            sub_clips.append(
                mp["ColorClip"](size=resolution, color=[0, 0, 0],
                                duration=(clip_def.source_end or 5) - (clip_def.source_start or 0))
            )
            continue
        clip = mp["VideoFileClip"](source).subclip(
            clip_def.source_start, clip_def.source_end
        )
        if clip_def.playback_rate != 1.0:
            clip = clip.speedx(clip_def.playback_rate)
        if not clip_def.muted:
            clip = clip.volumex(clip_def.volume)
        else:
            clip = clip.without_audio()
        sub_clips.append(clip)

    if len(sub_clips) == 1:
        return sub_clips[0].set_duration(duration)

    final = mp["concatenate_videoclips"](sub_clips)
    return final.set_duration(duration)


def apply_effects(clip, effects: List[Effect]):
    """Apply visual effects to a clip."""
    try:
        from moviepy.video.fx.all import blackwhite, colorx
    except ImportError:
        return clip

    # Hoist heavy imports ONCE — not inside per-frame transforms (30fps × duration)
    import numpy as np
    from PIL import Image, ImageFilter

    for eff in effects:
        p = eff.parameters
        if eff.effect_type == "grayscale":
            clip = blackwhite(clip)
        elif eff.effect_type == "blur":
            # MoviePy has no built-in blur; apply a PIL Gaussian blur per-frame
            radius = max(1, int(p.intensity * 10))
            def make_blur_transform(r):
                def blur_transform(get_frame, t):
                    frame = get_frame(t)
                    img = Image.fromarray(frame).filter(ImageFilter.GaussianBlur(radius=r))
                    return np.array(img)
                return blur_transform
            clip = clip.fl(make_blur_transform(radius))
        elif eff.effect_type == "brightness":
            clip = colorx(clip, p.intensity if p.intensity else 1.2)
        elif eff.effect_type == "sepia":
            intensity = p.intensity if p.intensity else 0.8
            def make_sepia_transform(si=intensity):
                def sepia_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    r, g, b = frame[:,:,0], frame[:,:,1], frame[:,:,2]
                    tr = 0.393*r + 0.769*g + 0.189*b
                    tg = 0.349*r + 0.686*g + 0.168*b
                    tb = 0.272*r + 0.534*g + 0.131*b
                    sepia = np.stack([np.minimum(tr, 255), np.minimum(tg, 255), np.minimum(tb, 255)], axis=-1)
                    result = frame * (1 - si) + sepia * si
                    return np.clip(result, 0, 255).astype(np.uint8)
                return sepia_transform
            clip = clip.fl(make_sepia_transform())
        elif eff.effect_type == "vintage":
            intensity = p.intensity if p.intensity else 0.5
            def make_vintage_transform(vi=intensity):
                def vintage_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    r, g, b = frame[:,:,0], frame[:,:,1], frame[:,:,2]
                    tr = 0.393*r + 0.769*g + 0.189*b
                    tg = 0.349*r + 0.686*g + 0.168*b
                    tb = 0.272*r + 0.534*g + 0.131*b
                    sepia = np.stack([np.minimum(tr, 255), np.minimum(tg, 255), np.minimum(tb, 255)], axis=-1)
                    result = frame * (1 - vi*0.6) + sepia * (vi*0.6)
                    result = np.clip(result * (0.8 + vi*0.3), 0, 255)
                    return result.astype(np.uint8)
                return vintage_transform
            clip = clip.fl(make_vintage_transform())
        elif eff.effect_type == "warm":
            intensity = p.intensity if p.intensity else 0.5
            def make_warm_transform(wi=intensity):
                def warm_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    frame[:,:,0] = np.minimum(frame[:,:,0] * (1 + wi*0.15), 255)  # boost red
                    frame[:,:,1] = np.minimum(frame[:,:,1] * (1 + wi*0.05), 255)  # slight green
                    frame[:,:,2] = frame[:,:,2] * (1 - wi*0.1)  # reduce blue
                    return np.clip(frame, 0, 255).astype(np.uint8)
                return warm_transform
            clip = clip.fl(make_warm_transform())
        elif eff.effect_type == "cool":
            intensity = p.intensity if p.intensity else 0.5
            def make_cool_transform(ci=intensity):
                def cool_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    frame[:,:,0] = frame[:,:,0] * (1 - ci*0.1)  # reduce red
                    frame[:,:,2] = np.minimum(frame[:,:,2] * (1 + ci*0.15), 255)  # boost blue
                    return np.clip(frame, 0, 255).astype(np.uint8)
                return cool_transform
            clip = clip.fl(make_cool_transform())
        elif eff.effect_type == "contrast":
            contrast_factor = 0.5 + (p.intensity if p.intensity else 0.5) * 1.5
            def make_contrast_transform(cf=contrast_factor):
                def contrast_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    mean = 128.0
                    result = (frame - mean) * cf + mean
                    return np.clip(result, 0, 255).astype(np.uint8)
                return contrast_transform
            clip = clip.fl(make_contrast_transform())
        elif eff.effect_type == "zoom":
            # Linear zoom interpolation — capture loop vars with default args to avoid closure bugs
            from_v = p.from_value or 1.0
            to_v = p.to_value or 1.3
            eff_start = eff.start_time - clip.start
            eff_end = eff.end_time - clip.start

            def make_zoom_transform(es=eff_start, ee=eff_end, fv=from_v, tv=to_v):
                def zoom_transform(get_frame, t):
                    frame = get_frame(t)
                    if es <= t <= ee:
                        frac = (t - es) / max(ee - es, 0.001)
                        scale = fv + (tv - fv) * frac
                        h, w = frame.shape[:2]
                        new_h, new_w = int(h * scale), int(w * scale)
                        img = Image.fromarray(frame).resize((new_w, new_h), Image.BILINEAR)
                        left = (new_w - w) // 2
                        top = (new_h - h) // 2
                        img = img.crop((left, top, left + w, top + h))
                        return np.array(img)
                    return frame
                return zoom_transform

            clip = clip.fl(make_zoom_transform())
    return clip


def apply_text_overlays(clip, overlays: List[TextOverlay], fps: int = 30):
    """Composite text overlays onto a clip."""
    if not overlays:
        return clip

    mp = _import_moviepy()
    w, h = clip.size
    txt_clips = []

    for overlay in overlays:
        style = overlay.style
        try:
            txt = mp["TextClip"](
                overlay.content,
                fontsize=style.font_size,
                color=style.color,
                font=style.font_family,
                align=style.alignment.capitalize(),
            )
        except Exception:
            # Fallback if font not found
            try:
                txt = mp["TextClip"](
                    overlay.content,
                    fontsize=style.font_size,
                    color=style.color,
                )
            except Exception:
                continue

        x = int(overlay.position.x * w - txt.w / 2)
        y = int(overlay.position.y * h - txt.h / 2)
        duration = overlay.end_time - overlay.start_time

        txt = (txt
               .set_position((x, y))
               .set_start(overlay.start_time - clip.start)
               .set_duration(duration))

        # Apply animation
        if overlay.animation == "fade_in":
            txt = txt.crossfadein(min(0.5, duration * 0.3))

        txt_clips.append(txt)

    if txt_clips:
        return mp["CompositeVideoClip"]([clip] + txt_clips)
    return clip


def apply_image_overlays(clip, overlays: List[ImageOverlay]):
    """Composite image overlays onto a clip."""
    if not overlays:
        return clip

    mp = _import_moviepy()
    w, h = clip.size
    img_clips = []

    for overlay in overlays:
        if not Path(overlay.file_path).exists():
            continue
        img = mp["ImageClip"](overlay.file_path)
        target_w = int(overlay.size.width * w)
        target_h = int(overlay.size.height * h)
        img = img.resize((target_w, target_h))
        x = int(overlay.position.x * w - target_w / 2)
        y = int(overlay.position.y * h - target_h / 2)
        duration = overlay.end_time - overlay.start_time
        img = (img
               .set_opacity(overlay.opacity)
               .set_position((x, y))
               .set_start(overlay.start_time - clip.start)
               .set_duration(duration))
        img_clips.append(img)

    if img_clips:
        return mp["CompositeVideoClip"]([clip] + img_clips)
    return clip


def apply_scene_audio(clip, scene: Scene):
    """Mix scene-local audio tracks (voiceover, SFX) into the clip."""
    if not scene.audio_tracks:
        return clip

    mp = _import_moviepy()
    audio_clips = []

    for track in scene.audio_tracks:
        if not Path(track.file_path).exists():
            continue
        a = mp["AudioFileClip"](track.file_path)
        if track.loop:
            a = a.audio_loop(duration=track.end_time - track.start_time)
        else:
            a = a.subclip(0, min(a.duration, track.end_time - track.start_time))
        a = a.volumex(track.volume)
        if track.fade_in > 0:
            a = a.audio_fadein(track.fade_in)
        if track.fade_out > 0:
            a = a.audio_fadeout(track.fade_out)
        # Scene audio uses scene-relative timing
        a = a.set_start(track.start_time)
        audio_clips.append(a)

    if not audio_clips:
        return clip

    if clip.audio:
        audio_clips.insert(0, clip.audio)

    mixed = mp["CompositeAudioClip"](audio_clips)
    return clip.set_audio(mixed)


def apply_global_audio(clip, audio_tracks: List[AudioTrack]):
    """Mix global audio tracks into the final clip."""
    if not audio_tracks:
        return clip

    mp = _import_moviepy()
    audio_clips = []

    for track in audio_tracks:
        if not Path(track.file_path).exists():
            continue
        a = mp["AudioFileClip"](track.file_path)
        if track.loop:
            a = a.audio_loop(duration=track.end_time - track.start_time)
        else:
            a = a.subclip(0, min(a.duration, track.end_time - track.start_time))
        a = a.volumex(track.volume)
        if track.fade_in > 0:
            a = a.audio_fadein(track.fade_in)
        if track.fade_out > 0:
            a = a.audio_fadeout(track.fade_out)
        a = a.set_start(track.start_time)
        audio_clips.append(a)

    if not audio_clips:
        return clip

    if clip.audio:
        audio_clips.insert(0, clip.audio)

    mixed = mp["CompositeAudioClip"](audio_clips)
    return clip.set_audio(mixed)


def add_watermark(clip, text: str = "PREVIEW"):
    """Add a watermark text overlay (preview only)."""
    mp = _import_moviepy()
    w, h = clip.size
    try:
        wm = mp["TextClip"](text, fontsize=36, color="white", font="Arial")
        wm = (wm
              .set_opacity(0.3)
              .set_position((w - wm.w - 20, h - wm.h - 20))
              .set_duration(clip.duration))
        return mp["CompositeVideoClip"]([clip, wm])
    except Exception:
        return clip


def concatenate_with_transitions(scene_clips: list, scenes: list):
    """Concatenate scene clips applying transitions."""
    mp = _import_moviepy()
    if not scene_clips:
        return mp["ColorClip"](size=(1920, 1080), color=[0, 0, 0], duration=1)

    result = scene_clips[0]
    for i in range(1, len(scene_clips)):
        prev_scene = scenes[i - 1]
        cur_scene = scenes[i]

        # Safely access transitions — handle None/missing
        out_trans = getattr(prev_scene.transitions, "out_transition", None) if prev_scene.transitions else None
        in_trans = getattr(cur_scene.transitions, "in_transition", None) if cur_scene.transitions else None

        next_clip = scene_clips[i]

        if out_trans and out_trans.transition_type == "fade":
            result = result.fadeout(out_trans.duration)
        if in_trans and in_trans.transition_type == "fade":
            next_clip = next_clip.fadein(in_trans.duration)

        result = mp["concatenate_videoclips"]([result, next_clip])

    return result
