<div align="center">

# StoryHack — AI-Powered Agentic Video Editor

[![Team VectorX](https://img.shields.io/badge/Team_VectorX-vectors_in_velocity-111827?style=for-the-badge&logo=dependabot&logoColor=22C55E)](https://github.com)

### *Transform manuscripts, PDFs & raw media into polished videos with AI*

[![Built at](https://img.shields.io/badge/Built%20at-MinedHackathon%202026-FF4D6A?style=for-the-badge&logo=hackclub&logoColor=white)](https://github.com)
[![Track](https://img.shields.io/badge/Track%201-CACTUS-00E5C0?style=for-the-badge&logo=target&logoColor=white)](https://github.com)
[![Team](https://img.shields.io/badge/Team-VectorX-7C6DFF?style=for-the-badge&logo=teamspeak&logoColor=white)](https://github.com)

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-15-000000?style=flat-square&logo=next.js&logoColor=white)](https://nextjs.org)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://typescriptlang.org)
[![Tailwind](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=flat-square&logo=openai&logoColor=white)](https://openai.com)
[![MoviePy](https://img.shields.io/badge/MoviePy-2.1-green?style=flat-square&logo=python&logoColor=white)](https://zulko.github.io/moviepy/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-Required-007808?style=flat-square&logo=ffmpeg&logoColor=white)](https://ffmpeg.org)

---

**StoryHack** is a full-stack, AI-first video editing platform that lets anyone turn a manuscript, PDF, or media file into a professional narrated video — entirely through natural language and a human-in-the-loop AI pipeline.

No video editing experience required. Just paste your content and let AI do the heavy lifting, while you stay in control at every step.

</div>

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Our Solution](#our-solution)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Manuscript-to-Video Pipeline](#manuscript-to-video-pipeline)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [AI Agents](#ai-agents)
- [Configuration](#configuration)
- [Organizers and Sponsors](#organizers-and-sponsors)
- [Team VectorX](#team-vectorx)

---

## Problem Statement

Creating video content from written material (research papers, manuscripts, educational text) is **time-consuming, expensive, and requires specialized skills**. Content creators, educators, and researchers need a faster way to go from text to video without learning complex editing software.

---

## Our Solution

**StoryHack** is an **agentic AI video editor** that automates the entire text-to-video workflow while keeping humans in the loop at every decision point:

1. **Paste or upload** your manuscript / PDF
2. **AI processes** it through a 4-stage pipeline (sectioning → summarization → scene building → visual strategy)
3. **You review & refine** at each stage — edit, reorder, regenerate anything
4. **AI generates** TTS narration, scene images, and assembles the final video
5. **Fine-tune** in the built-in timeline editor with natural language commands

---

## Key Features

### Manuscript-to-Video Pipeline
- **PDF Upload** — Upload any PDF, automatic text extraction
- **4-Stage AI Pipeline** — Sections → Summaries → Scene Blueprints → Visual Strategy
- **Human-in-the-Loop** — Edit, reorder, regenerate, and approve at every stage
- **Fast-Track Mode** — Skip all reviews, let AI handle everything automatically
- **TTS Narration** — OpenAI TTS with automatic text chunking for long scripts
- **Auto Video Assembly** — PIL scene images + TTS audio → MP4 via MoviePy

### Video Editor
- **Three-Panel Layout** — Agent panel, media viewer, scene timeline
- **Natural Language Editing** — Type commands like *"trim the intro to 5 seconds"*
- **Scene Timeline** — Drag-and-drop scene reordering
- **Multi-Tab Editing** — Script, audio, and visual overlay tabs
- **Version History** — Undo/redo with full timeline versioning

### 13 Specialized AI Agents
- **Intent Agent** — Understands natural language editing commands
- **Command Planner** — Converts intents into executable timeline operations
- **Manuscript Agent** — Intelligent document sectioning
- **Summary Agent** — Extractive + abstractive summarization
- **Scene Builder** — Narration scripts, transitions, timing
- **Visual Strategy** — Image/video prompt generation per scene
- **+ 7 more** — Audio, image, text, effects, timeline, preview, render agents

### Media Processing
- **Auto Scene Detection** — AI-powered scene boundary detection
- **Whisper Transcription** — Automatic speech-to-text
- **GPT-4o Vision** — On-screen content detection from video frames
- **Preview Generation** — Real-time preview rendering
- **HD Export** — 1080p final render with custom FPS/bitrate

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                      FRONTEND  (Next.js 15 · port 3000)             │
│                                                                      │
│  ┌────────────┐    ┌─────────────────┐    ┌────────────────────┐    │
│  │ Left Panel │    │  Center Panel   │    │   Right Panel      │    │
│  │            │    │                 │    │                    │    │
│  │ • Agent    │    │ • Video Player  │    │ • Scene Timeline   │    │
│  │   Status   │    │ • Chat Input    │    │ • Scene Cards      │    │
│  │ • Manu-   │    │ • Script Tab    │    │ • Drag & Drop      │    │
│  │   script   │    │ • Audio Tab     │    │   Reordering       │    │
│  │   Pipeline │    │ • Visuals Tab   │    │                    │    │
│  └────────────┘    └─────────────────┘    └────────────────────┘    │
│                                                                      │
└───────────────────────────┬──────────────────────────────────────────┘
                            │  REST API
┌───────────────────────────▼──────────────────────────────────────────┐
│                      BACKEND  (FastAPI · port 8000)                  │
│                                                                      │
│  ┌──────────────┐   ┌──────────────────┐   ┌────────────────────┐   │
│  │   6 Routers  │   │   10 Services    │   │   13 AI Agents     │   │
│  │              │   │                  │   │                    │   │
│  │ • project    │   │ • timeline       │   │ • manuscript       │   │
│  │ • intent     │   │ • openai         │   │ • summary          │   │
│  │ • timeline   │   │ • manuscript     │   │ • scene_builder    │   │
│  │ • preview    │   │ • pdf            │   │ • visual_strategy  │   │
│  │ • render     │   │ • visual_gen     │   │ • intent           │   │
│  │ • manuscript │   │ • render         │   │ • command_planner  │   │
│  │              │   │ • auto_process   │   │ • + 7 more         │   │
│  └──────────────┘   └──────────────────┘   └────────────────────┘   │
│                              │                                       │
│              ┌───────────────▼───────────────┐                      │
│              │        External Services       │                      │
│              │ • OpenAI GPT-4o  (AI Agents)   │                      │
│              │ • OpenAI Whisper (Transcribe)   │                      │
│              │ • OpenAI TTS-1   (Narration)   │                      │
│              │ • MoviePy + FFmpeg (Render)     │                      │
│              └───────────────────────────────┘                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Manuscript-to-Video Pipeline

The flagship feature — a 4-stage AI pipeline with human review at every step:

```
  INPUT              STAGE 1            STAGE 2             STAGE 3             STAGE 4             OUTPUT
┌──────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────┐
│          │    │   SECTIONS   │    │  SUMMARIES   │    │  BLUEPRINTS  │    │   VISUALS    │    │          │
│ Manuscript│───▶│              │───▶│              │───▶│              │───▶│              │───▶│  MP4     │
│    or    │    │ AI splits    │    │ AI generates │    │ AI builds    │    │ AI creates   │    │  Video   │
│   PDF    │    │ into logical │    │ summary +    │    │ narration    │    │ image/video  │    │  with    │
│          │    │ sections     │    │ key points   │    │ scripts +    │    │ prompts per  │    │  TTS     │
│          │    │              │    │ per section  │    │ scene design │    │ scene        │    │  Audio   │
│          │    │ Edit          │    │ Edit          │    │ Edit          │    │ Edit          │    │          │
│          │    │ Reorder       │    │ Regenerate    │    │ Regenerate    │    │ Regenerate    │    │          │
│          │    │ Approve       │    │ Approve       │    │ Approve       │    │ Approve       │    │          │
└──────────┘    └──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘    └──────────┘
```

| Stage | AI Agent | Input | Output | User Control |
|-------|----------|-------|--------|--------------|
| **1. Sections** | `manuscript_agent` | Raw text / PDF | Titled text sections | Edit title & content, reorder, approve |
| **2. Summaries** | `summary_agent` | Sections | Summary, key points, tone, duration | Edit, regenerate individual, approve |
| **3. Blueprints** | `scene_builder_agent` | Summaries | Narration script, on-screen text, transitions | Edit, regenerate individual, approve |
| **4. Visuals** | `visual_strategy_agent` | Blueprints | Image/video prompts, visual approach | Edit prompts, toggle approach, approve |
| **Finalize** | *Automated* | All approved data | TTS audio + scene images + MP4 | Auto-generated in background |

> **Fast-Track Mode:** One-click to auto-approve and process all stages in the background.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | Next.js 15, React 19, TypeScript 5 | UI framework & rendering |
| **Styling** | Tailwind CSS 3.4 | Utility-first design system |
| **Backend** | FastAPI 0.115, Uvicorn, Python 3.11+ | API server & async processing |
| **AI Models** | OpenAI GPT-4o | All 13 AI agents |
| **Speech-to-Text** | OpenAI Whisper | Audio transcription |
| **Text-to-Speech** | OpenAI TTS-1 | Narration audio generation |
| **Video Processing** | MoviePy 2.1, FFmpeg | Render, encode, assemble |
| **Image Generation** | Pillow (PIL) | Scene image rendering |
| **PDF Parsing** | PyPDF2 | PDF text extraction |
| **Data Validation** | Pydantic 2.10, pydantic-settings | Type-safe models & config |

---

## Getting Started

### Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.11+ |
| Node.js | 18+ |
| FFmpeg | Latest (on PATH) |
| OpenAI API Key | Required |

### Installation

```bash
# Clone the repository
git clone https://github.com/your-repo/storyhack.git
cd storyhack

# ── Backend Setup ──
cd backend
python -m venv venv
.\venv\Scripts\activate          # Windows
# source venv/bin/activate       # macOS/Linux
pip install -r requirements.txt

# Create environment file
echo OPENAI_API_KEY=sk-your-key-here > .env

# ── Frontend Setup ──
cd ../frontend
npm install
```

### Running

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

### Access Points

| Service | URL |
|---------|-----|
| <img src="https://img.shields.io/badge/App-1F2937?style=flat-square&logo=vercel&logoColor=white" alt="App" /> | http://localhost:3000 |
| <img src="https://img.shields.io/badge/API-1F2937?style=flat-square&logo=fastapi&logoColor=white" alt="API" /> | http://localhost:8000 |
| <img src="https://img.shields.io/badge/API_Docs-1F2937?style=flat-square&logo=readthedocs&logoColor=white" alt="API Docs" /> | http://localhost:8000/docs |
| <img src="https://img.shields.io/badge/Health-1F2937?style=flat-square&logo=statuspage&logoColor=white" alt="Health" /> | http://localhost:8000/health |

---

## API Reference

### Project Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/project/create` | Upload file & create project |
| `GET` | `/api/project/{id}` | Get project metadata |
| `GET` | `/api/project/{id}/processing-status` | Poll processing status |

### Natural Language Editing
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/intent` | NL command → Intent → CommandBatch |

### Timeline Operations
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/timeline/{id}` | Get current timeline |
| `POST` | `/api/timeline/apply` | Apply command batch |
| `POST` | `/api/timeline/undo` | Revert to previous version |
| `POST` | `/api/timeline/generate-narration` | AI narration + TTS for a scene |
| `POST` | `/api/timeline/detect-content` | GPT-4o Vision scene analysis |

### Preview & Export
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/preview/generate` | Start async preview render |
| `GET` | `/api/preview/status/{task_id}` | Poll preview status |
| `POST` | `/api/render/export` | Start async final render |
| `GET` | `/api/render/status/{task_id}` | Poll render status |

### Manuscript Pipeline (18 endpoints)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/manuscript/{id}/start` | Start pipeline with text |
| `POST` | `/api/manuscript/{id}/upload-pdf` | Start from PDF |
| `GET` | `/api/manuscript/{id}` | Get pipeline state |
| `PATCH` | `/api/manuscript/{id}/sections/{sid}` | Edit section |
| `POST` | `/api/manuscript/{id}/sections/approve` | Approve → Stage 2 |
| `PATCH` | `/api/manuscript/{id}/summaries/{sid}` | Edit summary |
| `POST` | `/api/manuscript/{id}/summaries/approve` | Approve → Stage 3 |
| `PATCH` | `/api/manuscript/{id}/blueprints/{bid}` | Edit blueprint |
| `POST` | `/api/manuscript/{id}/blueprints/approve` | Approve → Stage 4 |
| `PATCH` | `/api/manuscript/{id}/visuals/{vid}` | Edit visual prompts |
| `POST` | `/api/manuscript/{id}/visuals/approve` | Approve visuals |
| `POST` | `/api/manuscript/{id}/finalize` | Build timeline + render video |
| `POST` | `/api/manuscript/{id}/fast-track` | Auto-run all stages (background) |

---

## Project Structure

```
storyhack/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Environment & settings
│   ├── requirements.txt           # Python dependencies
│   ├── agents/                    # 13 AI agents
│   │   ├── manuscript_agent.py
│   │   ├── summary_agent.py
│   │   ├── scene_builder_agent.py
│   │   ├── visual_strategy_agent.py
│   │   ├── intent_agent.py
│   │   ├── command_planner_agent.py
│   │   └── ...
│   ├── routers/                   # 6 API routers
│   │   ├── project.py
│   │   ├── manuscript.py
│   │   ├── timeline.py
│   │   ├── intent.py
│   │   ├── preview.py
│   │   └── render.py
│   ├── services/                  # 10 business logic services
│   │   ├── openai_service.py
│   │   ├── manuscript_service.py
│   │   ├── visual_generation_service.py
│   │   ├── timeline_service.py
│   │   └── ...
│   ├── models/                    # Pydantic data models
│   │   ├── timeline.py
│   │   ├── manuscript.py
│   │   ├── intent.py
│   │   └── commands.py
│   └── utils/                     # Shared utilities
│
├── frontend/
│   ├── src/
│   │   ├── app/                   # Next.js pages
│   │   │   ├── page.tsx           # Landing / project creation
│   │   │   └── editor/[project_id]/
│   │   │       └── page.tsx       # Main editor workspace
│   │   ├── components/
│   │   │   ├── layout/            # ThreeColumnLayout, TopBar
│   │   │   ├── left-panel/        # AgentStatus, ManuscriptPipeline
│   │   │   ├── center-panel/      # VideoPlayer, ChatInput, Tabs
│   │   │   ├── right-panel/       # SceneTimeline
│   │   │   ├── modals/            # Settings, Suggestions, History
│   │   │   └── shared/            # Reusable UI components
│   │   ├── hooks/                 # React hooks
│   │   └── lib/                   # API client & types
│   ├── package.json
│   ├── tailwind.config.js
│   └── tsconfig.json
│
├── assets/                        # Default fonts & static assets
├── projects/                      # Runtime: project data
├── uploads/                       # Runtime: uploaded & generated media
├── previews/                      # Runtime: preview renders
├── exports/                       # Runtime: final exports
├── DOCUMENTATION.md               # Detailed technical documentation
└── README.md                      # ← You are here
```

---

## AI Agents

StoryHack employs **13 specialized AI agents**, each with a focused responsibility:

| Agent | Role | Model |
|-------|------|-------|
| `manuscript_agent` | Split raw text into logical sections | GPT-4o |
| `summary_agent` | Generate summary + key points per section | GPT-4o |
| `scene_builder_agent` | Build scene blueprints with narration & timing | GPT-4o |
| `visual_strategy_agent` | Generate image/video prompts per scene | GPT-4o |
| `intent_agent` | Parse NL editing commands into structured intents | GPT-4o |
| `command_planner_agent` | Convert intents to executable timeline commands | GPT-4o |
| `timeline_agent` | Apply command batches to timeline state | GPT-4o |
| `audio_agent` | Audio editing intelligence | GPT-4o |
| `image_agent` | Image overlay intelligence | GPT-4o |
| `text_agent` | Text overlay intelligence | GPT-4o |
| `effects_agent` | Visual effects intelligence | GPT-4o |
| `preview_agent` | Preview generation orchestration | GPT-4o |
| `render_agent` | Final render orchestration | GPT-4o |

---

## Configuration

### Environment Variables (`.env`)

| Variable | Required | Default | Description |
|----------|:--------:|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | OpenAI API key |
| `OPENAI_MODEL` | | `gpt-4o` | Model for AI agents |
| `API_HOST` | | `0.0.0.0` | Backend bind host |
| `API_PORT` | | `8000` | Backend bind port |
| `DEFAULT_WIDTH` | | `1920` | Export resolution width |
| `DEFAULT_HEIGHT` | | `1080` | Export resolution height |
| `DEFAULT_FPS` | | `30` | Export frame rate |
| `PREVIEW_WIDTH` | | `1280` | Preview resolution width |
| `PREVIEW_HEIGHT` | | `720` | Preview resolution height |
| `PREVIEW_FPS` | | `15` | Preview frame rate |

---

## Organizers and Sponsors

<div align="center">
  <img src="https://img.shields.io/badge/Organizer-Nirma%20University-8B5E3C?style=for-the-badge" alt="Nirma University" />
  <img src="https://img.shields.io/badge/Co--Organizer-Binghamton%20University-005A43?style=for-the-badge" alt="Binghamton University" />
  <img src="https://img.shields.io/badge/Track%20Sponsor-CACTUS%20AI%20Solutions-E11D48?style=for-the-badge" alt="CACTUS AI Solutions" />
</div>

<p align="center">
  Event organizers and sponsor ecosystem powering the MinedHackathon experience.
</p>

---

## Key Design Decisions

- **Human-in-the-Loop at Every Stage** — AI generates, humans validate. Every pipeline stage requires explicit approval before advancing.
- **Background Processing** — Video generation (TTS + images + MoviePy render) runs asynchronously so the UI never blocks.
- **TTS Text Chunking** — Long narrations are automatically split at sentence boundaries to respect OpenAI's 4096-character limit.
- **Async-Safe I/O** — All blocking file operations use `asyncio.to_thread()` to keep the FastAPI event loop responsive.
- **Graceful Degradation** — If TTS fails for any scene, the video still generates using image-only duration. No silent failures.
- **Fast-Track Mode** — One endpoint to auto-run all remaining pipeline stages in the background. Ideal for demos and power users.

---

## Team VectorX

Built by **Team VectorX** for **MinedHackathon 2026 — Track 1: CACTUS**

<table>
  <tr>
    <td align="center">
      <strong>Mehdi Namdar</strong><br/>
      <sub>Team Lead</sub><br/>
      <a href="https://github.com/memehdi14">
        <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" />
      </a>
      <a href="https://www.linkedin.com/in/mohammad-mehdi-namdar-042609327/">
        <img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" />
      </a>
    </td>
    <td align="center">
      <strong>Jay Pujara</strong><br/>
      <sub>Developer</sub><br/>
      <a href="https://github.com/jay-pujara">
        <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" />
      </a>
      <a href="https://www.linkedin.com/in/jay-pujara-599ba8265/">
        <img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" />
      </a>
    </td>
    <td align="center">
      <strong>Dev Chauhan</strong><br/>
      <sub>Developer</sub><br/>
      <a href="https://github.com/DevChahuhan-13">
        <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" />
      </a>
      <a href="https://www.linkedin.com/in/dev-chauhan-b479a1201/">
        <img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" />
      </a>
    </td>
    <td align="center">
      <strong>Lakshya Jain</strong><br/>
      <sub>Developer</sub><br/>
      <a href="https://github.com/lakshya2505">
        <img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" />
      </a>
      <a href="https://www.linkedin.com/in/contactlakshyajain/">
        <img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" />
      </a>
    </td>
  </tr>
</table>

---

<div align="center">

**Built at MinedHackathon 2026 | Track 1: CACTUS**

*Turning words into worlds, one manuscript at a time.*

</div>
