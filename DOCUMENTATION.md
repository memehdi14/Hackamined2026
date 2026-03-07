# StoryHack — AI-Powered Agentic Video Editor

> **CACTUS HackaMined 2026** | Team VectorX

An AI-assisted video editing platform that transforms manuscripts, PDFs, and raw media into polished videos through a human-in-the-loop pipeline powered by GPT-4o, OpenAI TTS, and MoviePy.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Tech Stack](#tech-stack)
3. [Getting Started](#getting-started)
4. [Manuscript-to-Video Pipeline](#manuscript-to-video-pipeline)
5. [Video Editing Flow](#video-editing-flow)
6. [API Reference](#api-reference)
7. [Frontend Structure](#frontend-structure)
8. [AI Agents](#ai-agents)
9. [Configuration](#configuration)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                     Next.js Frontend (3000)                  │
│  ┌──────────┐  ┌──────────────┐  ┌─────────────────────┐    │
│  │ Left     │  │ Center       │  │ Right               │    │
│  │ Panel    │  │ Panel        │  │ Panel               │    │
│  │ - Agent  │  │ - Video      │  │ - Scene Timeline    │    │
│  │   Status │  │ - Chat Input │  │ - Scene Cards       │    │
│  │ - Manu-  │  │ - Script/    │  │ - Drag & Drop       │    │
│  │   script │  │   Audio/     │  │                     │    │
│  │   Panel  │  │   Visuals    │  │                     │    │
│  └──────────┘  └──────────────┘  └─────────────────────┘    │
└────────────────────────┬─────────────────────────────────────┘
                         │ REST API
┌────────────────────────▼─────────────────────────────────────┐
│                   FastAPI Backend (8000)                      │
│  ┌─────────┐  ┌────────────┐  ┌──────────────────────────┐  │
│  │ Routers │  │ Services   │  │ AI Agents (13)           │  │
│  │ - project│  │ - timeline │  │ - manuscript_agent       │  │
│  │ - intent │  │ - openai   │  │ - summary_agent          │  │
│  │ - timeline│ │ - manuscript│ │ - scene_builder_agent    │  │
│  │ - preview│  │ - pdf      │  │ - visual_strategy_agent  │  │
│  │ - render │  │ - visual_  │  │ - intent_agent           │  │
│  │ - manu-  │  │   generation│ │ - command_planner_agent  │  │
│  │   script │  │ - render   │  │ - + 7 more               │  │
│  └─────────┘  └────────────┘  └──────────────────────────┘  │
│                         │                                     │
│              ┌──────────▼──────────┐                         │
│              │ OpenAI API          │                         │
│              │ - GPT-4o (agents)   │                         │
│              │ - Whisper (STT)     │                         │
│              │ - TTS (narration)   │                         │
│              └─────────────────────┘                         │
│              ┌─────────────────────┐                         │
│              │ MoviePy + FFmpeg    │                         │
│              │ - Preview render    │                         │
│              │ - Final export      │                         │
│              │ - Video assembly    │                         │
│              └─────────────────────┘                         │
└──────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer     | Technology                                          |
|-----------|-----------------------------------------------------|
| Frontend  | Next.js 15, React 19, TypeScript 5, Tailwind CSS 3  |
| Backend   | FastAPI 0.115, Uvicorn, Python 3.11+                |
| AI        | OpenAI GPT-4o, Whisper, TTS-1                       |
| Video     | MoviePy 2.1, FFmpeg, Pillow                         |
| PDF       | PyPDF2                                              |

---

## Getting Started

### Prerequisites

- **Python 3.11+** with `pip`
- **Node.js 18+** with `npm`
- **FFmpeg** on system PATH
- **OpenAI API key**

### Setup

```bash
# 1. Backend
cd backend
python -m venv venv
.\venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Create .env
echo OPENAI_API_KEY=sk-... > .env

# 2. Frontend
cd ../frontend
npm install
```

### Run

**Terminal 1 — Backend:**
```bash
cd backend
.\venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

**Open:** http://localhost:3000

---

## Manuscript-to-Video Pipeline

The core feature: transform a manuscript or PDF into a narrated video through a 4-stage AI pipeline with human review at every step.

```
 ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
 │  1. SECTIONS │────▶│ 2. SUMMARIES│────▶│ 3. BLUEPRINTS────▶│  4. VISUALS │────▶│  FINALIZE   │
 │              │     │             │     │             │     │             │     │             │
 │ AI splits    │     │ AI creates  │     │ AI builds   │     │ AI generates│     │ Build       │
 │ manuscript   │     │ summary +   │     │ scene-level │     │ image/video │     │ timeline +  │
 │ into logical │     │ key points  │     │ narration,  │     │ prompts per │     │ TTS audio + │
 │ sections     │     │ + duration  │     │ on-screen   │     │ scene       │     │ render MP4  │
 │              │     │ per section │     │ text, visual│     │             │     │             │
 │ ✏️ Edit      │     │ ✏️ Edit      │     │ ✏️ Edit      │     │ ✏️ Edit      │     │ 🎥 Video    │
 │ 🔄 Reorder   │     │ 🔄 Regenerate│     │ 🔄 Regenerate│     │ 🔄 Regenerate│     │    Output   │
 │ ✅ Approve   │     │ ✅ Approve   │     │ ✅ Approve   │     │ ✅ Approve   │     │             │
 └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
```

### Stage Details

| Stage | AI Agent | Input | Output | HITL Actions |
|-------|----------|-------|--------|--------------|
| **1. Sections** | `manuscript_agent` | Raw text / PDF | Titled text sections | Edit title/content, reorder, approve |
| **2. Summaries** | `summary_agent` | Sections | Summary, key points, tone, duration | Edit, regenerate individual, approve |
| **3. Blueprints** | `scene_builder_agent` | Summaries | Narration script, on-screen text, transitions, duration | Edit, regenerate individual, approve |
| **4. Visuals** | `visual_strategy_agent` | Blueprints | Image/video prompts, visual approach | Edit prompts, toggle approach, approve |
| **Finalize** | — | All approved data | `timeline.json` + MP4 video | Auto: TTS → scene images → video assembly |

### Fast-Track Mode

Skip all review stages with one click — AI processes everything automatically in the background without blocking the UI.

---

## Video Editing Flow

For video/audio file uploads (non-manuscript):

1. **Upload** media file (MP4, MP3, PNG, JPG, PDF)
2. **Auto-processing**: audio extraction → Whisper transcription → AI scene detection
3. **AI Chat**: natural language editing commands (e.g., "trim the intro to 5 seconds")
4. **Intent Pipeline**: NL → Intent → Command Batch → Timeline mutations
5. **Preview**: real-time preview generation
6. **Export**: final HD render with custom resolution/FPS/format

---

## API Reference

### Project Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/project/create` | Upload file, create project + auto-process |
| `GET` | `/api/project/{id}` | Get project metadata + timeline summary |
| `GET` | `/api/project/{id}/processing-status` | Poll auto-processing status |

### Natural Language Editing

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/intent` | Parse NL message → Intent → CommandBatch |

### Timeline

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/timeline/{id}` | Get current timeline |
| `POST` | `/api/timeline/apply` | Apply command batch |
| `POST` | `/api/timeline/undo` | Revert to previous version |
| `POST` | `/api/timeline/generate-narration` | AI narration + TTS for a scene |
| `POST` | `/api/timeline/detect-content` | GPT-4o Vision content detection |

### Preview & Export

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/preview/generate` | Start preview render (async) |
| `GET` | `/api/preview/status/{task_id}` | Poll preview status |
| `POST` | `/api/render/export` | Start final render (async) |
| `GET` | `/api/render/status/{task_id}` | Poll render status |

### Manuscript Pipeline

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/manuscript/{id}/start` | Start pipeline with text |
| `POST` | `/api/manuscript/{id}/upload-pdf` | Start pipeline from PDF |
| `GET` | `/api/manuscript/{id}` | Get full pipeline state |
| `PATCH` | `/api/manuscript/{id}/sections/{sid}` | Edit section |
| `POST` | `/api/manuscript/{id}/sections/reorder` | Reorder sections |
| `POST` | `/api/manuscript/{id}/sections/approve` | Approve → Stage 2 |
| `PATCH` | `/api/manuscript/{id}/summaries/{sid}` | Edit summary |
| `POST` | `/api/manuscript/{id}/summaries/regenerate/{sid}` | Regenerate one |
| `POST` | `/api/manuscript/{id}/summaries/approve` | Approve → Stage 3 |
| `PATCH` | `/api/manuscript/{id}/blueprints/{bid}` | Edit blueprint |
| `POST` | `/api/manuscript/{id}/blueprints/regenerate/{bid}` | Regenerate one |
| `POST` | `/api/manuscript/{id}/blueprints/approve` | Approve → Stage 4 |
| `PATCH` | `/api/manuscript/{id}/visuals/{vid}` | Edit visual prompts |
| `POST` | `/api/manuscript/{id}/visuals/regenerate/{vid}` | Regenerate one |
| `POST` | `/api/manuscript/{id}/visuals/approve` | Approve visuals |
| `POST` | `/api/manuscript/{id}/finalize` | Build timeline + generate video |
| `POST` | `/api/manuscript/{id}/generate-video` | Re-trigger video gen |
| `POST` | `/api/manuscript/{id}/fast-track` | Auto-run all stages (background) |

---

## Frontend Structure

```
frontend/src/
├── app/
│   ├── page.tsx                          # Landing — project creation
│   └── editor/[project_id]/page.tsx      # Main editor workspace
├── components/
│   ├── layout/
│   │   ├── ThreeColumnLayout.tsx         # Main 3-panel layout
│   │   └── TopBar.tsx                    # Header bar
│   ├── left-panel/
│   │   ├── AgentPipeline.tsx             # AI processing pipeline
│   │   ├── AgentStatusPanel.tsx          # Agent status display
│   │   └── ManuscriptPipelinePanel.tsx   # 4-stage manuscript UI
│   ├── center-panel/
│   │   ├── VideoPlayer.tsx               # Video preview player
│   │   ├── ChatInput.tsx                 # NL command input
│   │   ├── ScriptTab.tsx                 # Script/narration editor
│   │   ├── AudioTab.tsx                  # Audio track controls
│   │   └── VisualsTab.tsx                # Visual overlay controls
│   ├── right-panel/
│   │   └── SceneTimeline.tsx             # Scene cards + drag-drop
│   ├── modals/
│   │   ├── SettingsModal.tsx             # Project settings
│   │   ├── SuggestionPanel.tsx           # AI suggestions
│   │   └── VersionHistoryPanel.tsx       # Undo/version history
│   └── shared/
│       ├── ConfidenceBar.tsx             # AI confidence indicator
│       ├── LoadingOverlay.tsx            # Loading states
│       └── StatusBadge.tsx               # Status pills
├── hooks/
│   ├── useAgentStatus.ts                 # Agent polling hook
│   ├── usePreview.ts                     # Preview generation hook
│   ├── useRender.ts                      # Export render hook
│   └── useTimeline.ts                    # Timeline state hook
└── lib/
    ├── api.ts                            # API client (fetch wrapper)
    └── types.ts                          # TypeScript type definitions
```

---

## AI Agents

| Agent | Purpose | Model |
|-------|---------|-------|
| `manuscript_agent` | Split raw text into logical sections | GPT-4o |
| `summary_agent` | Generate summary + key points per section | GPT-4o |
| `scene_builder_agent` | Build scene blueprints with narration + visuals | GPT-4o |
| `visual_strategy_agent` | Generate image/video prompts per scene | GPT-4o |
| `intent_agent` | Parse NL editing commands → structured intents | GPT-4o |
| `command_planner_agent` | Convert intents → executable timeline commands | GPT-4o |
| `timeline_agent` | Apply command batches to timeline state | GPT-4o |
| `audio_agent` | Audio-specific editing intelligence | GPT-4o |
| `image_agent` | Image overlay intelligence | GPT-4o |
| `text_agent` | Text overlay intelligence | GPT-4o |
| `effects_agent` | Visual effects intelligence | GPT-4o |
| `preview_agent` | Preview generation orchestration | GPT-4o |
| `render_agent` | Final render orchestration | GPT-4o |

---

## Configuration

### Environment Variables (`.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | **Yes** | — | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o` | Model for all AI agents |
| `API_HOST` | No | `0.0.0.0` | Backend bind host |
| `API_PORT` | No | `8000` | Backend bind port |
| `PREVIEW_WIDTH` | No | `1280` | Preview resolution |
| `PREVIEW_HEIGHT` | No | `720` | Preview resolution |
| `PREVIEW_FPS` | No | `15` | Preview frame rate |
| `DEFAULT_WIDTH` | No | `1920` | Export resolution |
| `DEFAULT_HEIGHT` | No | `1080` | Export resolution |
| `DEFAULT_FPS` | No | `30` | Export frame rate |

### Directory Structure (auto-created)

| Directory | Purpose |
|-----------|---------|
| `projects/` | Project metadata + timelines |
| `uploads/` | Uploaded + generated media files |
| `previews/` | Preview render output |
| `exports/` | Final render output |
| `assets/` | Default fonts + static assets |

---

## Key Design Decisions

- **Human-in-the-Loop (HITL):** Every AI stage requires explicit user approval before advancing. Users can edit, regenerate, or reorder AI output at each step.
- **Background Processing:** Video generation (TTS + image rendering + MoviePy assembly) runs asynchronously — the UI polls for status updates.
- **TTS Chunking:** Long narration scripts are automatically split at sentence boundaries to respect OpenAI's 4096-character TTS limit.
- **Async-Safe I/O:** All file writes use `asyncio.to_thread()` to avoid blocking the FastAPI event loop.
- **Graceful Degradation:** If TTS fails for a scene, the video is still generated using image duration. Errors are logged, not swallowed.

---

*Built for CACTUS HackaMined 2026*
