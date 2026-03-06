"""
Configuration settings for StoryHack Agentic Video Editing System.
Reads from environment variables / .env file.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent  # workspace root


class Settings(BaseSettings):
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    # Directory paths (absolute)
    PROJECTS_DIR: Path = BASE_DIR / "projects"
    UPLOADS_DIR: Path = BASE_DIR / "uploads"
    PREVIEWS_DIR: Path = BASE_DIR / "previews"
    EXPORTS_DIR: Path = BASE_DIR / "exports"
    ASSETS_DIR: Path = BASE_DIR / "assets"

    # Server
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Preview render settings
    PREVIEW_WIDTH: int = 1280
    PREVIEW_HEIGHT: int = 720
    PREVIEW_FPS: int = 15

    # Final render defaults
    DEFAULT_WIDTH: int = 1920
    DEFAULT_HEIGHT: int = 1080
    DEFAULT_FPS: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# Ensure runtime directories exist
for d in [settings.PROJECTS_DIR, settings.UPLOADS_DIR,
          settings.PREVIEWS_DIR, settings.EXPORTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)
