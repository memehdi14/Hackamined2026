"""Time validation and normalization utilities."""
from typing import Optional


def clamp_time(t: float, min_t: float = 0.0, max_t: Optional[float] = None) -> float:
    """Clamp a time value to valid range."""
    t = max(min_t, t)
    if max_t is not None:
        t = min(max_t, t)
    return round(t, 6)


def is_within_scene(start: float, end: float, scene_start: float, scene_end: float) -> bool:
    """Check if a time range is within a scene's time range."""
    return start >= scene_start and end <= scene_end


def duration_of(start: float, end: float) -> float:
    """Compute duration from start/end times."""
    return round(end - start, 6)
