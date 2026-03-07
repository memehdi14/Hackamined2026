"""
Visual Generation Service
Generates PIL-based scene images + TTS audio + assembles video from manuscript pipeline.
Ported from reference project's VisualAgent / RenderAgent pattern.
"""
from __future__ import annotations
import asyncio
import os
import re
import textwrap
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from config import settings

# ── Design tokens (dark theme matching frontend) ────────────────────────────
BG      = (10, 11, 15)
BG2     = (22, 25, 37)
ACCENT  = (0, 229, 192)
ACCENT2 = (255, 77, 106)
ACCENT3 = (124, 109, 255)
TEXT1   = (232, 234, 242)
TEXT2   = (139, 144, 168)
TEXT3   = (85, 91, 117)

COLOR_MAP = {
    "accent": ACCENT,
    "accent2": ACCENT2,
    "accent3": ACCENT3,
}

RESOLUTION = (1920, 1080)


def _font(size: int = 24) -> ImageFont.FreeTypeFont:
    """Load a TrueType font, falling back to default."""
    for path in [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def generate_scene_image(
    scene_index: int,
    heading: str,
    narration_script: str,
    key_point: str = "",
    output_dir: str = "",
    scene_id: str = "",
    color_accent: str = "accent",
) -> str:
    """
    Generate a 1920x1080 scene image with heading, key point, and script excerpt.
    Returns the file path of the saved image.
    """
    os.makedirs(output_dir, exist_ok=True)
    W, H = RESOLUTION
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    color = COLOR_MAP.get(color_accent, ACCENT)

    # Gradient background
    for y in range(H):
        t = y / H
        r = int(BG[0] + (BG2[0] - BG[0]) * t)
        g = int(BG[1] + (BG2[1] - BG[1]) * t)
        b = int(BG[2] + (BG2[2] - BG[2]) * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Left accent bar
    draw.rectangle([(80, 180), (92, 900)], fill=color)

    # Scene number badge
    num = scene_index + 1
    draw.ellipse([120, 180, 186, 246], fill=color)
    draw.text((138, 192), str(num), fill=BG, font=_font(32))

    # Heading
    heading_text = (heading or f"Scene {num}")[:60]
    draw.text((210, 185), heading_text.upper(), fill=color, font=_font(34))

    # Divider
    draw.rectangle([(210, 252), (1820, 255)], fill=BG2)

    # Key point — large and prominent
    kp = key_point or ""
    # Auto-detect stat-card style if key_point has numbers
    has_stat = bool(re.search(r'\d+%|\d+\.\d+|million|billion', kp.lower()))

    if has_stat and kp:
        # Stat-card style — large centered number
        numbers = re.findall(r'[\d,.]+%?', kp)
        stat_value = numbers[0] if numbers else kp[:20]
        stat_font = _font(120)
        bbox = draw.textbbox((0, 0), stat_value, font=stat_font)
        tw = bbox[2] - bbox[0]
        cx = W // 2
        cy = H // 2 - 80
        draw.text((cx - tw // 2, cy - 80), stat_value, fill=color, font=stat_font)
        # Label below stat
        label = kp.replace(stat_value, "").strip(" -–—:,.")[:80]
        for i, line in enumerate(textwrap.wrap(label, 50)[:2]):
            lf = _font(32)
            bbox = draw.textbbox((0, 0), line, font=lf)
            tw = bbox[2] - bbox[0]
            draw.text((cx - tw // 2, cy + 80 + i * 45), line, fill=TEXT1, font=lf)
    else:
        # Text-card style
        for i, line in enumerate(textwrap.wrap(kp, 52)[:3]):
            draw.text((210, 285 + i * 64), line, fill=TEXT1, font=_font(44))

    # Script excerpt — smaller text below
    script = narration_script or ""
    y_script = 510 if not has_stat else 680
    for i, line in enumerate(textwrap.wrap(script, 88)[:6]):
        draw.text((210, y_script + i * 46), line, fill=TEXT2, font=_font(28))

    # Footer bar
    draw.rectangle([(0, 1028), (W, 1080)], fill=BG2)
    draw.text((210, 1042), "StoryHack · AI Agentic Video Editor · HackaMined 2026",
              fill=TEXT2, font=_font(22))

    # Scene badge
    draw.text((1550, 1042), f"Scene {num}", fill=TEXT3, font=_font(18))

    fname = f"{scene_id or f'scene_{scene_index}'}_visual.png"
    path = os.path.join(output_dir, fname)
    img.save(path, quality=95)
    return path


async def generate_manuscript_video(
    project_id: str,
    voice: str = "alloy",
) -> Optional[str]:
    """
    Generate a full video from manuscript pipeline data:
    1. Generate scene images (PIL)
    2. Generate TTS audio per scene (OpenAI)
    3. Assemble into MP4 with MoviePy
    Returns the video file path, or None on failure.
    """
    from services.manuscript_service import load_pipeline, pipeline_exists
    from services.timeline_service import load_timeline, save_timeline
    from services.openai_service import generate_tts
    from services.auto_process_service import _set_status

    try:
        return await _generate_manuscript_video_inner(project_id, voice)
    except Exception as e:
        import traceback
        traceback.print_exc()
        _set_status(project_id, "error", f"Video generation failed: {e}")
        return None


async def _generate_manuscript_video_inner(
    project_id: str,
    voice: str = "alloy",
) -> Optional[str]:
    from services.manuscript_service import load_pipeline, pipeline_exists
    from services.timeline_service import load_timeline, save_timeline
    from services.openai_service import generate_tts
    from services.auto_process_service import _set_status

    if not pipeline_exists(project_id):
        return None

    pipeline = load_pipeline(project_id)
    timeline = load_timeline(project_id)

    if not timeline.scenes:
        return None

    output_dir = str(settings.UPLOADS_DIR / project_id / "generated")
    os.makedirs(output_dir, exist_ok=True)

    _set_status(project_id, "processing", "Generating scene visuals…")

    # ── Step 1: Generate images for each scene ───────────────────────────────
    scene_data = []
    colors = ["accent", "accent2", "accent3"]
    for i, scene in enumerate(timeline.scenes):
        # PIL rendering is CPU-bound; run in a worker thread to keep API responsive.
        img_path = await asyncio.to_thread(
            generate_scene_image,
            i,
            scene.label,
            scene.narration_script or "",
            _extract_key_point(scene),
            output_dir,
            scene.scene_id,
            colors[i % len(colors)],
        )
        scene_data.append({
            "scene": scene,
            "image_path": img_path,
            "audio_path": None,
            "duration": scene.duration or 10.0,
        })

    # ── Step 2: Generate TTS audio for each scene ────────────────────────────
    import logging
    log = logging.getLogger(__name__)
    _set_status(project_id, "processing", "Generating narration audio…")
    for idx, sd in enumerate(scene_data):
        script = sd["scene"].narration_script or ""
        if not script.strip():
            continue
        try:
            audio_path = str(Path(output_dir) / f"{sd['scene'].scene_id}_audio.mp3")
            log.info("TTS scene %d/%d (%d chars)", idx + 1, len(scene_data), len(script))
            await generate_tts(
                text=script,
                output_path=audio_path,
                voice=voice,
            )
            sd["audio_path"] = audio_path
            log.info("TTS scene %d done: %s", idx + 1, audio_path)
        except Exception as exc:
            log.error("TTS scene %d FAILED: %s", idx + 1, exc, exc_info=True)
            # Scene will use image duration without audio

    # ── Step 3: Assemble video with MoviePy ──────────────────────────────────
    _set_status(project_id, "processing", "Assembling video…")
    # MoviePy encode is blocking/CPU-heavy; move it off the event loop.
    video_path = await asyncio.to_thread(_assemble_video, project_id, scene_data, output_dir)

    if video_path:
        # Update timeline with generated paths
        for sd in scene_data:
            scene = sd["scene"]
            # Add image path to scene's image_overlays if not already there
            if sd["image_path"]:
                from models.timeline import ImageOverlay, Position, Size
                scene.image_overlays = [ImageOverlay(
                    file_path=sd["image_path"],
                    start_time=scene.start_time,
                    end_time=scene.end_time,
                    position=Position(x=0.5, y=0.5),
                    size=Size(width=1.0, height=1.0),
                    opacity=1.0,
                )]
            # Update duration from TTS audio if available
            if sd["audio_path"]:
                from models.timeline import AudioTrack
                scene.audio_tracks = [AudioTrack(
                    file_path=sd["audio_path"],
                    start_time=0.0,
                    end_time=sd["duration"],
                    volume=1.0,
                    audio_type="voiceover",
                )]
            # Add clip pointing to the source video
            from models.timeline import Clip
            scene.clips = [Clip(
                source_file=video_path,
                source_start=scene.start_time,
                source_end=scene.end_time,
                timeline_start=scene.start_time,
                timeline_end=scene.end_time,
            )]

        # Store the generated video path in metadata
        import json
        meta_path = settings.PROJECTS_DIR / project_id / "metadata.json"
        if meta_path.exists():
            with open(meta_path, "r") as f:
                meta = json.load(f)
            meta["generated_video_path"] = video_path
            meta["source_file_path"] = video_path
            with open(meta_path, "w") as f:
                json.dump(meta, f, indent=2)

        # Update timeline source_document to the video path so frontend can derive sourceVideoUrl
        timeline.source_document = video_path
        # Recalculate total duration
        if scene_data:
            timeline.total_duration = sum(sd["duration"] for sd in scene_data)

        save_timeline(project_id, timeline)
        _set_status(project_id, "done", f"Video generated — {len(scene_data)} scenes")
    else:
        _set_status(project_id, "error", "Video assembly failed")

    return video_path


def _extract_key_point(scene) -> str:
    """Extract a key point from scene data for visual emphasis."""
    # Check text overlays for a key point
    if scene.text_overlays:
        return scene.text_overlays[0].content or ""
    # Fall back to first few words of narration
    if scene.narration_script:
        words = scene.narration_script.split()
        return " ".join(words[:12]) + ("…" if len(words) > 12 else "")
    return scene.label or ""


def _assemble_video(
    project_id: str,
    scene_data: list[dict],
    output_dir: str,
) -> Optional[str]:
    """
    Assemble scene images + TTS audio into a single MP4 using MoviePy 2.x.
    Returns the output video path, or None on failure.
    """
    try:
        from moviepy import (
            ImageClip, AudioFileClip, ColorClip,
            concatenate_videoclips, vfx,
        )
    except ImportError:
        return None

    clips = []
    W, H = RESOLUTION

    for sd in scene_data:
        img_path = sd["image_path"]
        audio_path = sd["audio_path"]
        duration = sd["duration"]

        if not img_path or not os.path.exists(img_path):
            clip = ColorClip(size=(W, H), color=(10, 11, 15), duration=duration)
        else:
            # Resize image to exact resolution
            with Image.open(img_path) as original:
                pil_img = original.resize((W, H), Image.LANCZOS)
            resized_path = os.path.join(output_dir, f"_tmp_{sd['scene'].scene_id}_resized.png")
            pil_img.save(resized_path)
            try:
                pil_img.close()
            except Exception:
                pass
            clip = ImageClip(resized_path, duration=duration)

        # Attach audio if available
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                # Use audio duration as scene duration
                actual_duration = audio.duration
                sd["duration"] = actual_duration
                clip = clip.with_duration(actual_duration)
                clip = clip.with_audio(audio)
            except Exception:
                pass

        # Apply simple fade effects (MoviePy 2.x API)
        try:
            clip = clip.with_effects([vfx.FadeIn(0.3), vfx.FadeOut(0.3)])
        except Exception:
            pass

        clips.append(clip)

    if not clips:
        return None

    output_path = os.path.join(output_dir, "manuscript_video.mp4")
    final = None
    try:
        final = concatenate_videoclips(clips, method="compose")

        # Recalculate timeline scene times based on actual durations
        cursor = 0.0
        for sd in scene_data:
            sd["scene"].start_time = cursor
            sd["scene"].end_time = cursor + sd["duration"]
            sd["scene"].duration = sd["duration"]
            cursor += sd["duration"]

        # Use a dedicated temp audio file path so we can handle Windows file-lock
        temp_audiofile = os.path.join(output_dir, "_temp_audio_mpy.mp4")
        try:
            final.write_videofile(
                output_path,
                fps=24,
                codec="libx264",
                audio_codec="aac",
                bitrate="6000k",
                audio_bitrate="192k",
                ffmpeg_params=["-crf", "20", "-preset", "fast"],
                logger=None,
                temp_audiofile=temp_audiofile,
            )
        except PermissionError:
            # MoviePy on Windows often fails to delete its temp audio file
            # after encoding. The video itself is written fine — ignore this.
            if not os.path.exists(output_path):
                raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        return None
    finally:
        if final:
            try:
                final.close()
            except Exception:
                pass
        for c in clips:
            try:
                c.close()
            except Exception:
                pass
        # Clean up temp audio file (may fail on Windows due to file locks)
        try:
            temp_audiofile_path = os.path.join(output_dir, "_temp_audio_mpy.mp4")
            if os.path.exists(temp_audiofile_path):
                os.remove(temp_audiofile_path)
        except OSError:
            pass

    return output_path if os.path.exists(output_path) else None
