"""
File service — upload, validate, cleanup.
"""
from __future__ import annotations
import os
import shutil
from pathlib import Path
from typing import Optional

from config import settings

ALLOWED_EXTENSIONS = {
    # Video
    ".mp4", ".mov", ".webm", ".avi", ".mkv",
    # Audio
    ".mp3", ".wav", ".aac",
    # Image
    ".png", ".jpg", ".jpeg", ".webp",
    # Document
    ".pdf",
}


def save_upload(project_id: str, filename: str, file_bytes: bytes) -> str:
    """Save an uploaded file and return its absolute path."""
    upload_dir = settings.UPLOADS_DIR / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / filename
    with open(dest, "wb") as f:
        f.write(file_bytes)
    return str(dest.resolve())


async def save_upload_streamed(project_id: str, filename: str, upload_file) -> str:
    """Stream an UploadFile to disk in chunks to avoid OOM on large files."""
    upload_dir = settings.UPLOADS_DIR / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / filename
    with open(dest, "wb") as f:
        while True:
            chunk = await upload_file.read(1024 * 1024)  # 1 MB chunks
            if not chunk:
                break
            f.write(chunk)
    return str(dest.resolve())


def validate_extension(filename: str) -> bool:
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


def file_exists(path: str) -> bool:
    return Path(path).exists()


def get_file_size(path: str) -> int:
    return Path(path).stat().st_size


def cleanup_project(project_id: str) -> None:
    """Delete all project-related files."""
    for d in [settings.PROJECTS_DIR, settings.UPLOADS_DIR,
              settings.PREVIEWS_DIR, settings.EXPORTS_DIR]:
        project_dir = d / project_id
        if project_dir.exists():
            shutil.rmtree(project_dir)
