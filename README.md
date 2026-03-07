# StoryHack Video Editing

StoryHack is an AI-assisted video editing application with a FastAPI backend and a Next.js frontend. It supports:
- Natural-language editing commands
- Timeline-based video editing
- AI scene/content detection
- Manuscript/PDF-to-video workflow
- Preview and export pipelines

## Tech Stack
- Frontend: Next.js, React, TypeScript, Tailwind CSS
- Backend: FastAPI, Pydantic, Uvicorn
- AI: OpenAI GPT-4o, Whisper, TTS
- Video: MoviePy 2.x, FFmpeg

## Repository Structure
- `frontend/`: UI and client logic
- `backend/`: API, agents, services, and models
- `assets/`: default assets and fonts
- `projects/`, `uploads/`, `previews/`, `exports/`: runtime project data and generated media

## Prerequisites
- Python 3.11+
- Node.js 18+
- FFmpeg available on PATH
- OpenAI API key

## Environment Setup
1. Copy `.env.example` to `.env`
2. Set required values, especially:
- `OPENAI_API_KEY`

## Backend Setup
```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Local URLs
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`

## Production Notes
- Configure multiple API workers behind a reverse proxy.
- Move runtime storage (`projects/`, `uploads/`, `previews/`, `exports/`) to persistent object storage.
- Add centralized logging/metrics for render, preview, and AI pipeline failures.
- Use a background queue (Celery/RQ/ARQ) for long-running media jobs.

## Quality Checklist
- Backend: compile checks pass
- Frontend: TypeScript check passes
- Dependencies: `pip check` passes with pinned versions

## License
Internal / hackathon project unless replaced by your team license.
