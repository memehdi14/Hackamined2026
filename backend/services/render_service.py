"""
Render Service — MoviePy 2.x video rendering.
Called ONLY by Preview Agent and Render Agent.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import List, Optional

from models.timeline import Timeline, Scene, TextOverlay, ImageOverlay, AudioTrack, Effect


def _hex_to_rgb(color: str, default=(0, 0, 0)):
    """Convert #RRGGBB or #RGB to RGB tuple for ColorClip."""
    if not color:
        return default
    c = color.strip().lstrip("#")
    try:
        if len(c) == 3:
            return tuple(int(ch * 2, 16) for ch in c)
        if len(c) == 6:
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        pass
    return default


def _import_moviepy():
    """Lazy import of MoviePy 2.x."""
    from moviepy import (
        VideoFileClip, ImageClip, ColorClip, TextClip,
        CompositeVideoClip, concatenate_videoclips, AudioFileClip,
        CompositeAudioClip, vfx, afx,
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
        "vfx": vfx,
        "afx": afx,
    }


def build_base_clip(scene: Scene, resolution: tuple = (1920, 1080)):
    """Build the base VideoClip for a scene by concatenating all clips."""
    mp = _import_moviepy()
    duration = scene.duration

    valid_clips = [c for c in scene.clips if c.source_file]
    if not valid_clips:
        return mp["ColorClip"](size=resolution, color=(0, 0, 0), duration=duration)

    sub_clips = []
    for clip_def in valid_clips:
        source = clip_def.source_file
        if not Path(source).exists():
            import logging
            logging.warning(f"Missing clip file, substituting black: {source}")
            sub_clips.append(
                mp["ColorClip"](size=resolution, color=(0, 0, 0),
                                duration=(clip_def.source_end or 5) - (clip_def.source_start or 0))
            )
            continue
        clip = mp["VideoFileClip"](source).subclipped(
            clip_def.source_start, clip_def.source_end
        )
        if clip_def.playback_rate != 1.0:
            clip = clip.with_speed_scaled(clip_def.playback_rate)
        if not clip_def.muted:
            clip = clip.with_volume_scaled(clip_def.volume)
        else:
            clip = clip.without_audio()
        sub_clips.append(clip)

    if len(sub_clips) == 1:
        return sub_clips[0].with_duration(duration)

    final = mp["concatenate_videoclips"](sub_clips)
    return final.with_duration(duration)


def apply_effects(clip, effects: List[Effect]):
    """Apply visual effects to a clip."""
    import numpy as np
    from PIL import Image, ImageFilter
    mp = _import_moviepy()
    vfx = mp["vfx"]

    for eff in effects:
        p = eff.parameters
        if eff.effect_type == "grayscale":
            clip = clip.with_effects([vfx.BlackAndWhite()])
        elif eff.effect_type == "blur":
            radius = max(1, int(p.intensity * 10))
            def make_blur_transform(r):
                def blur_transform(get_frame, t):
                    frame = get_frame(t)
                    img = Image.fromarray(frame).filter(ImageFilter.GaussianBlur(radius=r))
                    return np.array(img)
                return blur_transform
            clip = clip.transform(make_blur_transform(radius))
        elif eff.effect_type == "brightness":
            factor = p.intensity if p.intensity else 1.2
            clip = clip.with_effects([vfx.MultiplyColor(factor)])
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
            clip = clip.transform(make_sepia_transform())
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
            clip = clip.transform(make_vintage_transform())
        elif eff.effect_type == "warm":
            intensity = p.intensity if p.intensity else 0.5
            def make_warm_transform(wi=intensity):
                def warm_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    frame[:,:,0] = np.minimum(frame[:,:,0] * (1 + wi*0.15), 255)
                    frame[:,:,1] = np.minimum(frame[:,:,1] * (1 + wi*0.05), 255)
                    frame[:,:,2] = frame[:,:,2] * (1 - wi*0.1)
                    return np.clip(frame, 0, 255).astype(np.uint8)
                return warm_transform
            clip = clip.transform(make_warm_transform())
        elif eff.effect_type == "cool":
            intensity = p.intensity if p.intensity else 0.5
            def make_cool_transform(ci=intensity):
                def cool_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    frame[:,:,0] = frame[:,:,0] * (1 - ci*0.1)
                    frame[:,:,2] = np.minimum(frame[:,:,2] * (1 + ci*0.15), 255)
                    return np.clip(frame, 0, 255).astype(np.uint8)
                return cool_transform
            clip = clip.transform(make_cool_transform())
        elif eff.effect_type == "contrast":
            contrast_factor = 0.5 + (p.intensity if p.intensity else 0.5) * 1.5
            def make_contrast_transform(cf=contrast_factor):
                def contrast_transform(get_frame, t):
                    frame = get_frame(t).astype(np.float64)
                    mean = 128.0
                    result = (frame - mean) * cf + mean
                    return np.clip(result, 0, 255).astype(np.uint8)
                return contrast_transform
            clip = clip.transform(make_contrast_transform())
        elif eff.effect_type == "zoom":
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

            clip = clip.transform(make_zoom_transform())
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
                text=overlay.content,
                font_size=style.font_size,
                color=style.color,
                font=style.font_family,
            )
        except Exception:
            try:
                txt = mp["TextClip"](
                    text=overlay.content,
                    font_size=style.font_size,
                    color=style.color,
                )
            except Exception:
                continue

        x = int(overlay.position.x * w - txt.w / 2)
        y = int(overlay.position.y * h - txt.h / 2)
        duration = overlay.end_time - overlay.start_time
        start = overlay.start_time - clip.start

        bg_color = (style.background_color or "").strip().lower()
        if bg_color and bg_color != "transparent":
            padding = max(0, int(getattr(style, "background_padding", 16)))
            width_mul = max(1.0, float(getattr(style, "background_width_multiplier", 1.0)))
            max_ratio = max(0.2, min(1.0, float(getattr(style, "background_max_width_ratio", 0.6))))
            min_w_ratio = max(0.0, min(1.0, float(getattr(style, "background_min_width_ratio", 0.0))))
            min_h_ratio = max(0.0, min(1.0, float(getattr(style, "background_min_height_ratio", 0.0))))
            raw_w = int(max(txt.w * width_mul, txt.w + 2 * padding))
            bg_w = min(raw_w, int(w * max_ratio))
            bg_w = max(bg_w, txt.w + 2 * max(2, min(padding, 10)))
            bg_h = int(txt.h + 2 * padding)
            if min_w_ratio > 0:
                bg_w = max(bg_w, int(w * min_w_ratio))
            if min_h_ratio > 0:
                bg_h = max(bg_h, int(h * min_h_ratio))
            bg_x = int(overlay.position.x * w - bg_w / 2)
            bg_y = int(overlay.position.y * h - bg_h / 2)
            bg_opacity = max(0.1, min(1.0, float(getattr(style, "background_opacity", 0.92))))
            bg = (mp["ColorClip"](
                size=(max(2, bg_w), max(2, bg_h)),
                color=_hex_to_rgb(style.background_color, default=(8, 8, 8)),
                duration=duration,
            )
                  .with_opacity(bg_opacity)
                  .with_position((bg_x, bg_y))
                  .with_start(start)
                  .with_duration(duration))
            txt_clips.append(bg)

        txt = (txt
               .with_position((x, y))
               .with_start(start)
               .with_duration(duration))

        if overlay.animation == "fade_in":
            from moviepy import vfx
            txt = txt.with_effects([vfx.CrossFadeIn(min(0.5, duration * 0.3))])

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
        img = img.resized((target_w, target_h))
        x = int(overlay.position.x * w - target_w / 2)
        y = int(overlay.position.y * h - target_h / 2)
        duration = overlay.end_time - overlay.start_time
        img = (img
               .with_opacity(overlay.opacity)
               .with_position((x, y))
               .with_start(overlay.start_time - clip.start)
               .with_duration(duration))
        img_clips.append(img)

    if img_clips:
        return mp["CompositeVideoClip"]([clip] + img_clips)
    return clip


def apply_scene_audio(clip, scene: Scene):
    """Mix scene-local audio tracks (voiceover, SFX) into the clip."""
    if not scene.audio_tracks:
        return clip

    mp = _import_moviepy()
    afx = mp["afx"]
    audio_clips = []

    for track in scene.audio_tracks:
        if not Path(track.file_path).exists():
            continue
        a = mp["AudioFileClip"](track.file_path)
        if track.loop:
            a = a.with_effects([afx.AudioLoop(duration=track.end_time - track.start_time)])
        else:
            a = a.subclipped(0, min(a.duration, track.end_time - track.start_time))
        a = a.with_volume_scaled(track.volume)
        if track.fade_in > 0:
            a = a.with_effects([afx.AudioFadeIn(track.fade_in)])
        if track.fade_out > 0:
            a = a.with_effects([afx.AudioFadeOut(track.fade_out)])
        a = a.with_start(track.start_time)
        audio_clips.append(a)

    if not audio_clips:
        return clip

    if clip.audio:
        audio_clips.insert(0, clip.audio)

    mixed = mp["CompositeAudioClip"](audio_clips)
    return clip.with_audio(mixed)


def apply_global_audio(clip, audio_tracks: List[AudioTrack]):
    """Mix global audio tracks into the final clip."""
    if not audio_tracks:
        return clip

    mp = _import_moviepy()
    afx = mp["afx"]
    audio_clips = []

    for track in audio_tracks:
        if not Path(track.file_path).exists():
            continue
        a = mp["AudioFileClip"](track.file_path)
        if track.loop:
            a = a.with_effects([afx.AudioLoop(duration=track.end_time - track.start_time)])
        else:
            a = a.subclipped(0, min(a.duration, track.end_time - track.start_time))
        a = a.with_volume_scaled(track.volume)
        if track.fade_in > 0:
            a = a.with_effects([afx.AudioFadeIn(track.fade_in)])
        if track.fade_out > 0:
            a = a.with_effects([afx.AudioFadeOut(track.fade_out)])
        a = a.with_start(track.start_time)
        audio_clips.append(a)

    if not audio_clips:
        return clip

    if clip.audio:
        audio_clips.insert(0, clip.audio)

    mixed = mp["CompositeAudioClip"](audio_clips)
    return clip.with_audio(mixed)


def add_watermark(clip, text: str = "PREVIEW"):
    """Add a watermark text overlay (preview only)."""
    mp = _import_moviepy()
    w, h = clip.size
    try:
        wm = mp["TextClip"](text=text, font_size=36, color="white", font="Arial")
        wm = (wm
              .with_opacity(0.3)
              .with_position((w - wm.w - 20, h - wm.h - 20))
              .with_duration(clip.duration))
        return mp["CompositeVideoClip"]([clip, wm])
    except Exception:
        return clip


def concatenate_with_transitions(scene_clips: list, scenes: list):
    """Concatenate scene clips applying transitions."""
    mp = _import_moviepy()
    vfx = mp["vfx"]
    if not scene_clips:
        return mp["ColorClip"](size=(1920, 1080), color=(0, 0, 0), duration=1)

    result = scene_clips[0]
    for i in range(1, len(scene_clips)):
        prev_scene = scenes[i - 1]
        cur_scene = scenes[i]

        out_trans = getattr(prev_scene.transitions, "out_transition", None) if prev_scene.transitions else None
        in_trans = getattr(cur_scene.transitions, "in_transition", None) if cur_scene.transitions else None

        next_clip = scene_clips[i]

        if out_trans and out_trans.transition_type == "fade":
            result = result.with_effects([vfx.FadeOut(out_trans.duration)])
        if in_trans and in_trans.transition_type == "fade":
            next_clip = next_clip.with_effects([vfx.FadeIn(in_trans.duration)])

        result = mp["concatenate_videoclips"]([result, next_clip])

    return result
