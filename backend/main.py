"""
StoryHack Agentic Video Editing System — FastAPI Backend
Main application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from config import settings
from routers import project, intent, timeline, preview, render
from routers import manuscript

app = FastAPI(
    title="StoryHack Agentic Video Editor API",
    description="AI-powered video editing system — CACTUS HackaMined 2026",
    version="1.0.0",
)

# CORS — allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(project.router)
app.include_router(intent.router)
app.include_router(timeline.router)
app.include_router(preview.router)
app.include_router(render.router)
app.include_router(manuscript.router)

# Serve generated previews and exports as static files
for static_dir, mount_path in [
    (settings.PREVIEWS_DIR, "/previews"),
    (settings.EXPORTS_DIR, "/exports"),
    (settings.UPLOADS_DIR, "/uploads"),
]:
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount(mount_path, StaticFiles(directory=str(static_dir)), name=mount_path.lstrip("/"))


@app.get("/")
async def root():
    return {
        "name": "StoryHack Agentic Video Editor API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
