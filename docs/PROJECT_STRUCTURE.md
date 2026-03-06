# PROJECT_STRUCTURE.md
# Folder and File Structure — StoryHack Agentic Video Editing System

---

## 1. ROOT STRUCTURE

```
storyhack-agentic-editor/
├── frontend/               # Next.js application
├── backend/                # FastAPI application
├── uploads/                # Uploaded source files (runtime, gitignored)
├── previews/               # Generated preview videos (runtime, gitignored)
├── exports/                # Final exported videos (runtime, gitignored)
├── projects/               # Project state files (runtime, gitignored)
├── assets/                 # Static assets (fonts, default images)
├── docs/                   # Reference markdown files (AI_RULES.md, etc.)
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 2. FRONTEND STRUCTURE

```
frontend/
├── public/
│   └── favicon.ico
├── src/
│   ├── app/
│   │   ├── layout.tsx                  # Root layout
│   │   ├── page.tsx                    # Upload / Home page (route: /)
│   │   └── editor/
│   │       └── [project_id]/
│   │           └── page.tsx            # Main editor page (route: /editor/{id})
│   ├── components/
│   │   ├── layout/
│   │   │   ├── TopBar.tsx              # Back, project name, Settings, Export
│   │   │   └── ThreeColumnLayout.tsx   # Left/Center/Right column wrapper
│   │   ├── left-panel/
│   │   │   ├── AgentPipeline.tsx       # Plan→Draft→Review→Refine→Export steps
│   │   │   └── AgentStatusPanel.tsx    # List of agents with status badges
│   │   ├── center-panel/
│   │   │   ├── VideoPlayer.tsx         # HTML5 video player with controls
│   │   │   ├── TabBar.tsx              # Script / Visuals / Audio tabs
│   │   │   ├── ScriptTab.tsx           # Narration script + AI suggestion
│   │   │   ├── VisualsTab.tsx          # Visual options grid
│   │   │   ├── AudioTab.tsx            # Audio settings (placeholder)
│   │   │   └── ChatInput.tsx           # NL instruction input + send button
│   │   ├── right-panel/
│   │   │   └── SceneTimeline.tsx       # Scene list with status, play, edit
│   │   ├── modals/
│   │   │   ├── SuggestionPanel.tsx     # AI edit suggestion approval modal
│   │   │   ├── SettingsModal.tsx       # Resolution, fps, export format
│   │   │   └── VersionHistoryPanel.tsx # Timeline version history list
│   │   └── shared/
│   │       ├── StatusBadge.tsx         # Active / Idle / Error badge
│   │       ├── ConfidenceBar.tsx       # Visual confidence indicator
│   │       └── LoadingOverlay.tsx      # Spinner overlay
│   ├── hooks/
│   │   ├── useTimeline.ts              # Timeline state management
│   │   ├── useAgentStatus.ts           # Polling agent statuses
│   │   ├── usePreview.ts               # Preview URL and status polling
│   │   └── useRender.ts                # Render task status polling
│   ├── lib/
│   │   ├── api.ts                      # All fetch calls to FastAPI backend
│   │   └── types.ts                    # TypeScript types for timeline, commands, agents
│   └── styles/
│       └── globals.css                 # Tailwind base imports
├── tailwind.config.ts
├── tsconfig.json
├── next.config.ts
└── package.json
```

---

## 3. BACKEND STRUCTURE

```
backend/
├── main.py                             # FastAPI app entry point
├── requirements.txt
├── .env                                # Environment variables (gitignored)
├── config.py                           # Settings (paths, API keys, model names)
├── routers/
│   ├── project.py                      # POST /api/project/create, GET /api/project/{id}
│   ├── intent.py                       # POST /api/intent
│   ├── timeline.py                     # POST /api/timeline/apply, GET /api/timeline/{id}
│   │                                   # POST /api/timeline/undo
│   ├── preview.py                      # POST /api/preview/generate, GET /api/preview/status/{task_id}
│   └── render.py                       # POST /api/render/export, GET /api/render/status/{task_id}
├── agents/
│   ├── intent_agent.py                 # Intent Agent
│   ├── command_planner_agent.py        # Command Planner Agent
│   ├── timeline_agent.py               # Timeline Agent (no LLM)
│   ├── text_agent.py                   # Text Agent
│   ├── image_agent.py                  # Image Agent
│   ├── audio_agent.py                  # Audio Agent
│   ├── effects_agent.py                # Effects Agent
│   ├── preview_agent.py                # Preview Agent (no LLM)
│   └── render_agent.py                 # Render Agent (no LLM)
├── models/
│   ├── timeline.py                     # Pydantic models for all timeline schemas
│   ├── commands.py                     # Pydantic models for all Edit Commands
│   ├── intent.py                       # Pydantic models for Intent Object
│   └── responses.py                    # Pydantic models for API responses
├── services/
│   ├── timeline_service.py             # Load/save/validate timeline.json
│   ├── render_service.py               # MoviePy + FFmpeg rendering logic
│   ├── audio_service.py                # FFmpeg silence detection
│   ├── file_service.py                 # File upload, validation, cleanup
│   └── openai_service.py               # OpenAI API wrapper
└── utils/
    ├── id_generator.py                 # UUID generation helpers
    ├── time_utils.py                   # Time validation, normalization
    └── validators.py                   # Command and timeline validators
```

---

## 4. PROJECTS DIRECTORY STRUCTURE (Runtime)

Each project gets its own directory:

```
projects/
└── {project_id}/
    ├── timeline.json                   # Current timeline state
    ├── timeline_v1.json                # Version 1 snapshot
    ├── timeline_v2.json                # Version 2 snapshot
    └── metadata.json                   # Project name, created_at, source file path
```

---

## 5. UPLOADS DIRECTORY STRUCTURE (Runtime)

```
uploads/
└── {project_id}/
    ├── source.pdf                      # Original uploaded document
    ├── source_video.mp4                # Original uploaded video (if applicable)
    ├── background_music.mp3            # Audio upload
    └── images/
        ├── diagram_1.png
        └── chart_2.png
```

---

## 6. PREVIEWS DIRECTORY STRUCTURE (Runtime)

```
previews/
└── {project_id}/
    ├── preview_v1_scene-001.mp4
    ├── preview_v2_scene-001.mp4
    ├── preview_v3_full.mp4
    └── preview_v4_scene-002.mp4
```

---

## 7. EXPORTS DIRECTORY STRUCTURE (Runtime)

```
exports/
└── {project_id}/
    └── final_{timeline_id}_v4.mp4
```

---

## 8. ASSETS DIRECTORY STRUCTURE

```
assets/
├── fonts/
│   ├── Inter-Bold.ttf
│   ├── Inter-Regular.ttf
│   └── Inter-Italic.ttf
└── defaults/
    ├── black_background.png            # 1920x1080 pure black
    └── watermark_template.png          # PREVIEW watermark overlay
```

---

## 9. DOCS DIRECTORY STRUCTURE

```
docs/
├── AI_RULES.md
├── TIMELINE_STRUCTURE.md
├── EDIT_COMMANDS.md
├── AGENT_ROLES.md
├── AGENT_WORKFLOW.md
├── UI_REQUIREMENTS.md
├── MEDIA_OPERATIONS.md
├── RENDERING_LOGIC.md
├── PROJECT_STRUCTURE.md
└── DEVELOPMENT_STEPS.md
```

---

## 10. KEY FILES REFERENCE

| File | Purpose |
|---|---|
| `backend/main.py` | FastAPI app initialization, CORS, router registration |
| `backend/config.py` | `OPENAI_API_KEY`, `UPLOAD_DIR`, `PREVIEW_DIR`, `EXPORT_DIR`, `PROJECTS_DIR` |
| `backend/agents/intent_agent.py` | First agent in every request pipeline |
| `backend/agents/timeline_agent.py` | Only file that writes to `timeline.json` |
| `backend/services/render_service.py` | Only file that calls FFmpeg/MoviePy for output |
| `frontend/src/lib/api.ts` | Single file for all backend API calls |
| `frontend/src/lib/types.ts` | TypeScript interfaces matching all Pydantic models |
| `frontend/src/components/modals/SuggestionPanel.tsx` | Human-in-loop approval UI |

---

## 11. ENVIRONMENT VARIABLES (.env)

```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
UPLOAD_DIR=/app/uploads
PREVIEW_DIR=/app/previews
EXPORT_DIR=/app/exports
PROJECTS_DIR=/app/projects
ASSETS_DIR=/app/assets
MAX_UPLOAD_SIZE_MB=500
PREVIEW_RESOLUTION=1280x720
PREVIEW_FPS=15
FINAL_FPS=30
FINAL_RESOLUTION=1920x1080
BACKEND_URL=http://localhost:8000
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```
