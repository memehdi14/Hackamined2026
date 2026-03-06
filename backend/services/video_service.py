"""
Video service — FFprobe / MoviePy-based video metadata extraction.
Read-only: never modifies the source file.
"""
from __future__ import annotations
import json
import subprocess
from pathlib import Path
from typing import Optional


def probe_video(path: str) -> dict:
    """
    Extract video metadata (duration, width, height, fps, has_audio, codec).
    Uses FFprobe first; falls back to MoviePy if FFprobe is unavailable.
    Returns dict with keys: duration, width, height, fps, has_audio, codec.
    """
    if not Path(path).exists():
        raise FileNotFoundError(f"Video file not found: {path}")

    result = _probe_ffprobe(path)
    if result:
        return result

    return _probe_moviepy(path)


def _probe_ffprobe(path: str) -> Optional[dict]:
    """Try to extract metadata using FFprobe (fast, no Python deps)."""
    try:
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return None

        data = json.loads(result.stdout)

        # Find video stream
        video_stream = None
        has_audio = False
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video" and not video_stream:
                video_stream = stream
            if stream.get("codec_type") == "audio":
                has_audio = True

        if not video_stream:
            return None

        # Parse FPS from r_frame_rate (e.g. "30/1" or "30000/1001")
        fps = 30
        r_fps = video_stream.get("r_frame_rate", "")
        if "/" in r_fps:
            num, den = r_fps.split("/")
            if int(den) > 0:
                fps = round(int(num) / int(den), 2)
        elif r_fps:
            fps = float(r_fps)

        duration = float(data.get("format", {}).get("duration", 0))
        if duration <= 0:
            duration = float(video_stream.get("duration", 10))

        return {
            "duration": round(duration, 3),
            "width": int(video_stream.get("width", 1920)),
            "height": int(video_stream.get("height", 1080)),
            "fps": int(round(fps)),
            "has_audio": has_audio,
            "codec": video_stream.get("codec_name", "unknown"),
        }
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError, Exception):
        return None


def _probe_moviepy(path: str) -> dict:
    """Fallback: extract metadata using MoviePy (slower, requires import)."""
    try:
        from moviepy.editor import VideoFileClip
        clip = VideoFileClip(str(path))
        result = {
            "duration": round(clip.duration, 3),
            "width": clip.size[0],
            "height": clip.size[1],
            "fps": int(clip.fps),
            "has_audio": clip.audio is not None,
            "codec": "unknown",
        }
        clip.close()
        return result
    except Exception:
        # Absolute fallback — sensible defaults
        return {
            "duration": 10.0,
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "has_audio": False,
            "codec": "unknown",
        }


def extract_audio(video_path: str, output_dir: str) -> Optional[str]:
    """
    Extract audio track from a video file as WAV.
    Returns output path, or None if extraction fails.
    """
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    out_path = output / f"{Path(video_path).stem}_audio.wav"

    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-vn",  # no video
            "-acodec", "pcm_s16le",
            "-ar", "16000",  # 16kHz for speech recognition
            "-ac", "1",      # mono
            str(out_path),
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        if result.returncode == 0 and out_path.exists():
            return str(out_path)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    return None
