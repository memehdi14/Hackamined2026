<p align="center">
  <h1 align="center">StoryHack</h1>
  <p align="center">
    <strong>AI-Powered Agentic Video Editor</strong><br/>
    Natural language commands &bull; Manuscript-to-video pipeline &bull; Human-in-the-loop AI
  </p>
  <p align="center">
    <em>Team VectorX &mdash; CACTUS HackaMined 2026</em>
  </p>
</p>

---

## What is StoryHack?

StoryHack is a full-stack AI-powered video editing platform where users create and edit videos using **natural language commands** instead of traditional timeline drag-and-drop. It supports two input paths:

1. **Upload a video** — AI auto-generates scenes, transcriptions, narration, and detects on-screen content
2. **Paste a manuscript or PDF** — AI converts academic papers into video through a 4-stage human-in-the-loop pipeline

Every AI action requires **explicit human approval** before modifying the timeline. LLMs parse and plan — they never directly mutate state.

---

## Key Features

- **Natural Language Editing** — Type "add a title saying HELLO WORLD" or "trim 3 seconds from the start" and AI handles the rest
- **13 Specialized AI Agents** — Intent parsing, command planning, narration, content detection, manuscript processing, and more
- **25 Deterministic Edit Commands** — Scene management, text/image overlays, audio tracks, effects, transitions, clip operations
- **Human-in-the-Loop Everywhere** — Suggestion panel with confidence scores, approve/reject before any change applies
- **Dual Preview System** — Instant CSS preview (<1ms) during editing + MoviePy pixel-perfect final render
- **Manuscript-to-Video Pipeline** — PDF upload → section → summarize → blueprint → visuals → video (4 HITL stages)
- **AI Narration & TTS** — GPT-4o writes narration from visual context, OpenAI TTS generates voiceover, auto-subtitles
- **Content Detection** — GPT-4o Vision identifies text, diagrams, logos in video frames for targeted replacement
- **Full Undo/Redo** — Version snapshots on every mutation
- **Video Export** — H.264 MP4 with all effects, transitions, and mixed audio

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 15.1.6, React 19, TypeScript 5, Tailwind CSS 3.4 |
| **Backend** | FastAPI, Python 3.13, uvicorn, Pydantic 2.10 |
| **AI** | OpenAI GPT-4o (text + vision), Whisper (STT), TTS (tts-1) |
| **Video** | MoviePy 1.0.3 + FFmpeg |
| **PDF** | PyPDF2 3+ |
| **Storage** | Disk-based JSON (zero external dependencies) |

---

## Architecture

```
┌──────────────┐     ┌─────────────────┐     ┌─────────────────────────┐
│   Next.js    │────▶│   FastAPI        │────▶│   OpenAI GPT-4o         │
│   Frontend   │◀────│   Backend        │◀────│   Whisper / TTS         │
│   (React 19) │     │   (13 Agents)    │     │   Vision (multimodal)   │
└──────────────┘     │   (10 Services)  │     └─────────────────────────┘
                     │   (6 Routers)    │
                     └────────┬─────────┘
                              │
                     ┌────────▼─────────┐
                     │  MoviePy/FFmpeg  │
                     │  Video Rendering │
                     └──────────────────┘
```

### Agentic Pipeline (per chat message)

```
User chat message
  → Intent Agent (GPT-4o) — parse NL to structured intent
  → Command Planner (GPT-4o) — convert intent to edit commands
  → Human Review — approve/reject in suggestion panel
  → Timeline Agent (deterministic) — apply commands, version, save
  → UI refreshes with result
```

---

## System Scale

| Metric | Count |
|--------|-------|
| AI Agents | 13 (9 GPT-4o + 4 deterministic) |
| Backend Services | 10 |
| API Routers | 6 |
| API Endpoints | 31 |
| Pydantic Models | 22 (15 timeline + 7 manuscript) |
| Edit Command Types | 25 |
| Visual Effects | 10 |
| Documentation Files | 11 |

---

## Quick Start

### Prerequisites

- Python 3.13+
- Node.js 18+
- FFmpeg installed and on PATH
- OpenAI API key (GPT-4o, Whisper, TTS access)

### Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd storyhack

# 2. Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Start the backend
cd backend
pip install -r requirements.txt
python main.py
# Server starts on http://localhost:8000

# 4. Start the frontend (new terminal)
cd frontend
npm install
npm run dev
# App starts on http://localhost:3000
```

### Verify

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs (Swagger UI)

---

## Project Structure

```
storyhack/
├── backend/
│   ├── main.py                    # FastAPI app, CORS, router registration
│   ├── config.py                  # Pydantic settings, env vars, paths
│   ├── requirements.txt           # Python dependencies
│   ├── agents/                    # 13 AI agents
│   │   ├── intent_agent.py        # NL → structured intent (GPT-4o)
│   │   ├── command_planner_agent.py # Intent → edit commands (GPT-4o)
│   │   ├── timeline_agent.py      # Deterministic command execution
│   │   ├── text_agent.py          # Narration & text generation
│   │   ├── image_agent.py         # Image overlay management
│   │   ├── audio_agent.py         # Audio & voiceover management
│   │   ├── effects_agent.py       # Visual effects & transitions
│   │   ├── preview_agent.py       # Preview rendering orchestration
│   │   ├── render_agent.py        # Export rendering orchestration
│   │   ├── manuscript_agent.py    # Stage 1: manuscript sectioning
│   │   ├── summary_agent.py       # Stage 2: section summarization
│   │   ├── scene_builder_agent.py # Stage 3: scene blueprint generation
│   │   └── visual_strategy_agent.py # Stage 4: visual asset planning
│   ├── services/                  # 10 business logic services
│   │   ├── openai_service.py      # All OpenAI API calls (single point)
│   │   ├── render_service.py      # MoviePy video rendering
│   │   ├── timeline_service.py    # Timeline CRUD & versioning
│   │   ├── project_service.py     # Project lifecycle management
│   │   ├── auto_process_service.py # Background video processing
│   │   ├── audio_service.py       # FFmpeg audio extraction
│   │   ├── preview_service.py     # Preview generation
│   │   ├── narration_service.py   # TTS + subtitle generation
│   │   ├── manuscript_service.py  # Manuscript pipeline orchestration
│   │   └── visual_generation_service.py # Visual asset generation
│   ├── routers/                   # 6 API routers (31 endpoints)
│   │   ├── project.py             # /api/project/*
│   │   ├── intent.py              # /api/intent
│   │   ├── timeline.py            # /api/timeline/*
│   │   ├── preview.py             # /api/preview/*
│   │   ├── render.py              # /api/render/*
│   │   └── manuscript.py          # /api/manuscript/* (17 endpoints)
│   ├── models/                    # Pydantic data models
│   │   ├── timeline.py            # 15 timeline classes
│   │   └── manuscript.py          # 7 manuscript classes
│   └── utils/                     # Shared utilities
├── frontend/
│   ├── package.json               # Next.js 15.1.6, React 19
│   ├── next.config.ts             # API proxy rewrites
│   ├── tailwind.config.js         # Tailwind CSS configuration
│   └── src/
│       ├── app/                   # Next.js App Router pages
│       │   ├── page.tsx           # Homepage (upload/manuscript)
│       │   └── editor/[id]/       # Editor page
│       ├── components/            # React components
│       │   ├── layout/            # ThreeColumnLayout
│       │   ├── left-panel/        # ManuscriptPipelinePanel
│       │   └── ...                # VideoPlayer, Chat, SceneTimeline, etc.
│       ├── lib/                   # API client functions (31 functions)
│       └── types/                 # TypeScript interfaces
├── docs/                          # 11 documentation files
│   └── CAPABILITIES.md            # Complete system reference
├── assets/                        # Default assets & fonts
├── projects/                      # Runtime: project data (JSON)
├── uploads/                       # Runtime: uploaded media files
├── previews/                      # Runtime: preview renders
├── exports/                       # Runtime: final exports
├── .env.example                   # Environment variable template
└── .gitignore
```

---

## Scalability

### Current Architecture (Hackathon)
- Single-process FastAPI + Next.js dev server
- Disk-based JSON storage
- Background tasks via FastAPI BackgroundTask
- All AI calls through single OpenAI service

### Production-Ready Path

| Component | Upgrade Path |
|-----------|-------------|
| **API** | gunicorn + uvicorn workers behind Nginx/ALB — stateless, scales linearly |
| **Renders** | Celery/ARQ workers with Redis queue — GPU instances for parallel video processing |
| **Storage** | S3/Cloudflare R2 — infinite scale, CDN-cached media delivery |
| **Database** | PostgreSQL + Redis — swap 2 service functions, schema already Pydantic-validated |
| **AI** | Async batch with `asyncio.gather()` — parallel GPT-4o + Whisper + TTS calls |
| **Frontend** | Vercel edge deployment — SSR, automatic CDN, zero-config scaling |

### Why It Scales

- **Stateless API** — No server-side sessions. Any worker handles any request. Load-balance with zero code changes.
- **Modular agents** — 13 independent agents, each deployable/replaceable separately.
- **AI provider swappable** — All OpenAI calls in one service file. Switch to Azure OpenAI, Anthropic, or local LLMs by changing one file.
- **Streamed uploads** — 1MB chunked writes prevent OOM on GB-scale files.
- **Resolution-independent** — 0–1 normalized coordinates work at any output resolution.
- **Task queue ready** — Background tasks + status polling API already built. Drop in Celery for distributed workers.

---

## Deployment

### Docker

```bash
# Backend
docker build -t storyhack-backend -f Dockerfile.backend .
docker run -p 8000:8000 --env-file .env storyhack-backend

# Frontend
docker build -t storyhack-frontend -f Dockerfile.frontend .
docker run -p 3000:3000 storyhack-frontend
```

### Cloud Options

| Platform | Frontend | Backend | Estimated Cost |
|----------|----------|---------|---------------|
| Vercel + Railway | Vercel (free) | Railway ($5/mo) | ~$5/mo |
| AWS | Amplify + CloudFront | ECS Fargate + ALB | ~$30/mo |
| Azure | Static Web Apps | Container Apps | ~$25/mo |
| GCP | Cloud Run | Cloud Run | ~$20/mo |

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o` | LLM model name |
| `API_HOST` | No | `0.0.0.0` | Backend bind address |
| `API_PORT` | No | `8000` | Backend port |

---

## Documentation

| Document | Description |
|----------|-------------|
| [CAPABILITIES.md](docs/CAPABILITIES.md) | Complete system reference — all 13 agents, 31 endpoints, 25 commands |
| [AGENT_ROLES.md](docs/AGENT_ROLES.md) | Agent responsibilities and boundaries |
| [AGENT_WORKFLOW.md](docs/AGENT_WORKFLOW.md) | Agent pipeline flow diagrams |
| [EDIT_COMMANDS.md](docs/EDIT_COMMANDS.md) | All 25 edit command specifications |
| [TIMELINE_STRUCTURE.md](docs/TIMELINE_STRUCTURE.md) | timeline.json schema reference |
| [RENDERING_LOGIC.md](docs/RENDERING_LOGIC.md) | MoviePy rendering pipeline details |
| [MEDIA_OPERATIONS.md](docs/MEDIA_OPERATIONS.md) | FFmpeg/MoviePy media processing |
| [PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) | File/folder organization |
| [UI_REQUIREMENTS.md](docs/UI_REQUIREMENTS.md) | Frontend component specifications |
| [AI_RULES.md](docs/AI_RULES.md) | AI behavior constraints and rules |
| [DEVELOPMENT_STEPS.md](docs/DEVELOPMENT_STEPS.md) | Build order and development log |

---

## API Reference

31 endpoints across 6 routers. Full details in [CAPABILITIES.md](docs/CAPABILITIES.md#all-31-api-endpoints).

| Router | Endpoints | Key Operations |
|--------|-----------|---------------|
| **Project** | 4 | Create, metadata, processing status, audio extraction |
| **Intent** | 1 | NL → intent → command batch |
| **Timeline** | 5 | Get, apply commands, undo, narration, content detection |
| **Preview** | 2 | Generate preview, check status |
| **Render** | 2 | Export video, check status |
| **Manuscript** | 17 | Full 4-stage HITL pipeline (PDF upload, sections, summaries, blueprints, visuals, finalize) |

---

## License

Built for CACTUS HackaMined 2026 by **Team VectorX**.

---

<p align="center">
  <strong>StoryHack</strong> — Edit videos with words, not clicks.
</p>
