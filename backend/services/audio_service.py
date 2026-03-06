"""
Audio service — FFmpeg-based silence detection (read-only).
"""
from __future__ import annotations
import json
import subprocess
import re
from typing import List, Dict


def detect_silence(audio_path: str, threshold_db: float = -30.0, min_duration: float = 0.5) -> List[Dict]:
    """
    Use FFmpeg silencedetect filter to find silent regions.
    Returns list of {"start": float, "end": float} dicts.
    Read-only — does NOT modify the audio file.
    """
    cmd = [
        "ffmpeg", "-i", audio_path,
        "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration}",
        "-f", "null", "-"
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=60
        )
        output = result.stderr  # ffmpeg writes to stderr
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    regions = []
    starts = re.findall(r"silence_start: ([\d.]+)", output)
    ends = re.findall(r"silence_end: ([\d.]+)", output)

    for i, (s, e) in enumerate(zip(starts, ends)):
        regions.append({"start": float(s), "end": float(e)})

    return regions
