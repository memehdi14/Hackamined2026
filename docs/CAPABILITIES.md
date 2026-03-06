# StoryHack — Complete System Reference

> **Team VectorX** | CACTUS HackaMined 2026
> AI-powered agentic video editing — natural language commands, auto-processing, and manuscript-to-video pipeline.

---

## Table of Contents

1. [How It Works (TL;DR)](#how-it-works)
2. [Tech Stack](#tech-stack)
3. [The 9 AI Agents](#the-9-ai-agents)
4. [Two Input Paths](#two-input-paths)
5. [Path A — Video Upload Flow](#path-a--video-upload-flow)
6. [Path B — Manuscript / PDF Flow](#path-b--manuscript--pdf-flow)
7. [Natural Language Editing (Core Loop)](#natural-language-editing-core-loop)
8. [AI Narration & TTS](#ai-narration--tts)
9. [Content Detection & Replacement](#content-detection--replacement)
10. [25 Edit Commands](#25-edit-commands)
11. [Rendering & Effects](#rendering--effects)
12. [All 30 API Endpoints](#all-30-api-endpoints)
13. [Frontend Features](#frontend-features)
14. [Key Design Decisions](#key-design-decisions)

---

## How It Works

```
┌─────────────────────────────────────────────────────────────────┐
│  USER                                                           │
│  Uploads a video OR pastes a manuscript / PDF                   │
└──────────────┬──────────────────────────────────┬───────────────┘
               │                                  │
       ┌───────▼──────┐                  ┌────────▼─────────┐
       │  VIDEO PATH  │                  │ MANUSCRIPT PATH  │
       │ Auto-process │                  │ 4-stage HITL AI  │
       │ in background│                  │ pipeline         │
       └───────┬──────┘                  └────────┬─────────┘
               │                                  │
               └──────────┬───────────────────────┘
                          ▼
              ┌───────────────────────┐
              │    EDITOR (timeline)  │
              │  3-column layout      │
              │  video preview + chat │
              └───────────┬───────────┘
                          │  user types NL command
                          ▼
         ┌──────────────────────────────────┐
         │  AGENTIC PIPELINE                │
         │  Intent → Planner → HITL →       │
         │  Timeline Agent → Preview/Render │
         └──────────────────────────────────┘
```

**One sentence**: User uploads media, AI auto-generates scenes, user edits via natural language chat, AI agents parse → plan → apply changes with human approval, then render.

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **Frontend** | Next.js 15, TypeScript, Tailwind CSS | Editor UI, video player, chat, scene timeline |
| **Backend** | FastAPI (Python 3.13), uvicorn | API server, agent orchestration, file I/O |
| **AI — Text** | OpenAI GPT-4o | Intent parsing, command planning, narration writing, scene generation |
| **AI — Vision** | OpenAI GPT-4o multimodal | Content detection (text/diagrams/logos in video frames) |
| **AI — Speech** | OpenAI Whisper | Audio transcription |
| **AI — Voice** | OpenAI TTS (tts-1, voice: alloy) | Voiceover generation |
| **Video** | MoviePy + FFmpeg | Rendering, effects, transitions, audio mixing, probing |
| **PDF** | PyPDF2 | Text extraction from uploaded PDFs |
| **Storage** | Disk-based JSON | timeline.json, metadata.json, command batches, version history |

---

## The 9 AI Agents

Every action in the system is handled by a specialized agent. No agent does another's job.

| # | Agent | File | LLM? | Triggered By | What It Does |
|---|-------|------|------|-------------|--------------|
| 1 | **Intent Agent** | `agents/intent_agent.py` | GPT-4o | Every chat message | Parses NL → structured IntentObject (action, target, time, confidence). Asks clarification if ambiguous. |
| 2 | **Command Planner** | `agents/command_planner_agent.py` | GPT-4o | Intent Agent output | Converts IntentObject → CommandBatch (1+ EditCommands). Finds matching target_ids in timeline. |
| 3 | **Timeline Agent** | `agents/timeline_agent.py` | **None** | User approves batch | Pure deterministic. Applies commands to timeline.json, validates, versions, recalculates times. |
| 4 | **Text Agent** | `agents/text_agent.py` | GPT-4o | Narration/text generation | Generates text content, subtitle formatting, rephrasing, tone adjustment. |
| 5 | **Image Agent** | `agents/image_agent.py` | GPT-4o | Image overlay actions | Suggests images, validates uploads, calculates position/size. |
| 6 | **Audio Agent** | `agents/audio_agent.py` | GPT-4o | Audio actions | Manages voiceover, background music, SFX selection. |
| 7 | **Effects Agent** | `agents/effects_agent.py` | GPT-4o | Filter/zoom/transition actions | Suggests effects, validates parameters (intensity, timing). |
| 8 | **Preview Agent** | `agents/preview_agent.py` | None | After timeline change | Orchestrates MoviePy to render scene/full preview video. |
| 9 | **Render Agent** | `agents/render_agent.py` | None | User clicks Export | Orchestrates final full-quality video export with all effects, overlays, audio, transitions. |

### Agent Pipeline (per chat message)

```
User types: "add a title saying HELLO WORLD"
     │
     ▼
 ┌─────────────────┐   POST /api/intent
 │  Intent Agent    │   Calls GPT-4o with message + timeline summary
 │  (GPT-4o)       │   Returns: { action: "add", target_type: "text", ... }
 └────────┬────────┘
          │ if ambiguous → return clarification question, STOP
          ▼
 ┌─────────────────┐
 │ Command Planner │   Receives IntentObject + full timeline.json
 │  (GPT-4o)       │   Returns: CommandBatch { commands: [add_text {...}] }
 └────────┬────────┘
          │
          ▼
 ┌─────────────────┐   Frontend shows Suggestion Panel
 │  HUMAN REVIEW   │   User sees: "Add text 'HELLO WORLD' at center"
 │  (Approve/Reject)│  Confidence bar, icon, approve/reject buttons
 └────────┬────────┘
          │ user clicks Approve → POST /api/timeline/apply
          ▼
 ┌─────────────────┐
 │ Timeline Agent  │   No LLM — pure logic. Validates, applies command,
 │  (Deterministic) │  increments version, saves to disk, recalculates times.
 └────────┬────────┘
          │
          ▼
     Timeline updated → UI refreshes → video player shows new overlay
```

**Key principle**: LLMs parse + plan, but never mutate state. The Timeline Agent is 100% deterministic — no hallucination risk in the apply phase.

---

## Two Input Paths

### Path A: Video Upload
Upload MP4/MOV → AI auto-generates scenes + transcript → enter editor

### Path B: Manuscript / PDF
Paste text or upload PDF → 4-stage AI pipeline with HITL → finalize → enter editor

Both paths converge into the **same editor** with the same `timeline.json` format.

---

## Path A — Video Upload Flow

**Trigger**: User uploads a video file on the homepage.

```
Upload MP4 → POST /api/project/create
     │
     ├─ 1. Save file to disk (streamed, 1MB chunks — no OOM)
     ├─ 2. ffprobe → extract duration, resolution, FPS
     ├─ 3. Populate Scene 1 + Clip (synchronous — editor never blank)
     ├─ 4. Return project_id to frontend → redirect to /editor/{id}
     │
     └─ Background Task (auto_process_project):
          │
          ├─ a. FFmpeg extracts audio → audio_extracted.aac
          ├─ b. Whisper transcribes audio → full transcript text
          ├─ c. GPT-4o generates 3–6 scenes from transcript + duration
          │      Each scene: label, clip boundaries, narration from transcript
          ├─ d. Write scenes to timeline.json with fade transitions
          ├─ e. GPT-4o Vision: extract frames → detect on-screen content
          │      (text, diagrams, logos, objects per scene)
          └─ f. Status → "done"
```

**Frontend polls** `GET /api/project/{id}/processing-status` every 2s. When "done" → auto-refreshes timeline and scene list.

### What auto-processing produces:
- 3–6 scenes with smart labels (from GPT-4o)
- Accurate clip boundaries (contiguous, no gaps)
- Real transcript words as narration_script (not hallucinated)
- Fade transitions between all scenes
- Extracted audio as global voiceover track
- Detected on-screen elements per scene (text, charts, logos)

---

## Path B — Manuscript / PDF Flow

**Trigger**: User pastes manuscript text or uploads a PDF.

### PDF Upload
```
Upload PDF → POST /api/manuscript/{id}/upload-pdf
     │
     ├─ PyPDF2 extracts text from all pages
     ├─ Extracts metadata (page count, title, author)
     └─ Auto-starts Stage 1 (sectioning)
```

### 4-Stage HITL Pipeline

Every stage: AI generates → user reviews/edits → user approves → next stage.

```
Stage 1: SECTIONING                    Stage 2: SUMMARIZATION
┌──────────────────────┐               ┌──────────────────────┐
│ Manuscript Agent     │               │ Summary Agent        │
│ (GPT-4o)             │               │ (GPT-4o)             │
│                      │   approve     │                      │   approve
│ Raw text → logical   │──────────────▶│ Sections → concise   │──────────▶
│ sections with titles │               │ summaries + bullets  │
│                      │               │ + suggested duration │
│ HITL: edit, reorder  │               │ HITL: edit, re-roll  │
└──────────────────────┘               └──────────────────────┘

Stage 3: SCENE BUILDING                Stage 4: VISUAL STRATEGY
┌──────────────────────┐               ┌──────────────────────┐
│ Scene Builder Agent  │               │ Visual Strategy Agent│
│ (GPT-4o)             │               │ (GPT-4o)             │
│                      │   approve     │                      │   approve
│ Summaries → scene    │──────────────▶│ Blueprints → visual  │──────────▶
│ blueprints (duration,│               │ plans, image prompts,│
│ tone, narration,     │               │ approach (stock/AI/  │
│ on-screen text)      │               │ screencast/animation)│
│ HITL: edit, re-roll  │               │ HITL: edit, re-roll  │
└──────────────────────┘               └──────────────────────┘

     │ After Stage 4 approval:
     ▼
POST /api/manuscript/{id}/finalize
     │
     └─ Converts pipeline → timeline.json with scenes, durations, narration
        → Redirects to /editor/{id}
```

### Per-stage endpoints:
- **PATCH** `sections/{id}`, `summaries/{id}`, `blueprints/{id}`, `visuals/{id}` — edit
- **POST** `*/regenerate/{id}` — re-roll one item with AI
- **POST** `*/approve` — approve all & advance to next stage

---

## Natural Language Editing (Core Loop)

Once in the editor, the user edits entirely via chat. Every message follows the same pipeline:

```
"trim 2 seconds from the start"  →  Intent Agent  →  Command Planner  →  Suggestion Panel  →  Apply
```

### What the user can say (examples):
| User Says | Agent Interprets | Command Generated |
|-----------|-----------------|-------------------|
| "Add a title saying HELLO" | action: add, target: text | `add_text` with centered position |
| "Make it bigger" | action: style, target: text | `style_text` → font_size increased |
| "Delete that image" | action: delete, target: image | `delete_image` on matched image_id |
| "Trim the first 3 seconds" | action: trim, target: clip | `trim` → new_source_start: 3.0 |
| "Make it black and white" | action: add_filter | `add_filter` → filter_type: grayscale |
| "Add a zoom in effect" | action: add_effect | `add_zoom` → direction: in |
| "Set volume to 50%" | action: set_volume | `set_clip_volume` → volume: 0.5 |
| "Add background music" | action: add, target: audio | `add_audio` with audio_type: bgm |
| "Add a fade transition" | action: add_transition | `add_transition` → type: fade |
| "Mute this scene" | action: mute | `mute_clip` on scene's clip |

### Ambiguity handling:
If the Intent Agent can't determine what the user means, it returns a **clarification question** instead of guessing. Example:
- User: "make it look better" → Agent asks: "Would you like to adjust brightness, add a filter, or change the color tone?"

### Suggestion Panel (HITL gate):
Every command batch is shown to the user before execution:
- Human-readable label (e.g., "Add Text Overlay")
- Detail description (e.g., "Content: HELLO WORLD, Font: Bebas Neue 64px")
- Confidence bar (color-coded: green >80%, yellow 60-80%, red <60%)
- **Approve** or **Reject** buttons
- Nothing touches timeline.json until user approves

---

## AI Narration & TTS

**Trigger**: Click "AI Generate" on a scene's Script tab, or "Generate All Scripts + TTS" button.

```
POST /api/timeline/generate-narration { project_id, scene_id }
     │
     ├─ 1. Load scene context (label, duration, overlays, clip info)
     ├─ 2. Extract 3 frames from scene video (if no image overlays) via MoviePy
     ├─ 3. GPT-4o multimodal: frames + context → narration script
     │      (uses actual visual content to write relevant voiceover)
     ├─ 4. OpenAI TTS: narration text → MP3 audio file
     ├─ 5. Auto-create subtitles:
     │      Split text into sentences → distribute timing → TextOverlay[]
     │      Positioned at bottom-center, Poppins font, white text
     ├─ 6. Add voiceover AudioTrack to scene
     └─ 7. Save timeline → return updated state
```

### "Generate All" bulk mode:
One button iterates all scenes without narration, calls the above sequentially with progress bar.

---

## Content Detection & Replacement

**Auto-runs** during video processing. Can also be manually triggered per scene.

```
POST /api/timeline/detect-content { project_id, scene_id }
     │
     ├─ 1. Extract 4 frames per scene clip (at evenly spaced timestamps)
     ├─ 2. Send frames to GPT-4o Vision with structured JSON prompt
     ├─ 3. AI identifies:
     │      - On-screen TEXT (titles, captions, watermarks, code)
     │      - DIAGRAMS / charts (flowcharts, graphs)
     │      - LOGOS / brand elements
     │      - Notable OBJECTS (people, products, backgrounds)
     ├─ 4. Returns DetectedElement[] with:
     │      type, content, position, confidence, editable, suggestion
     └─ 5. Displayed in Visuals tab for user review
```

### Replacement flow:
```
User: "replace the bar graph with a pie chart"
  → Intent Agent: action=replace_element, target_hint="bar graph"
  → Command Planner: matches element_id from detected_elements
  → Timeline Agent: creates replacement overlay, marks original as replaced
```

**Smart limitation**: If user asks to replace physical objects in actual video footage (e.g., "replace the car"), the Intent Agent explains this isn't possible — it can only replace detected overlays like text, charts, and logos.

---

## 25 Edit Commands

All applied **deterministically** by Timeline Agent (no LLM in apply phase).

### Scene (3)
| Command | What It Does |
|---------|-------------|
| `add_scene` | Insert new empty scene at index |
| `delete_scene` | Remove a scene |
| `update_narration` | Set/update narration script text |

### Text Overlays (5)
| Command | What It Does |
|---------|-------------|
| `add_text` | Add text overlay with content, position, style, animation |
| `delete_text` | Remove a text overlay |
| `replace_text` | Change text content |
| `move_text` | Reposition (x, y in 0–1 range) |
| `style_text` | Change font, size, color, bold, italic, alignment |

### Image Overlays (4)
| Command | What It Does |
|---------|-------------|
| `add_image` | Add image overlay with path, position, size, timing |
| `delete_image` | Remove an image overlay |
| `replace_image` | Swap image file |
| `resize_image` | Change width/height |

### Audio (4)
| Command | What It Does |
|---------|-------------|
| `add_audio` | Add audio track (voiceover, bgm, sfx) |
| `delete_audio` | Remove audio track |
| `replace_audio` | Swap audio file |
| `set_audio_volume` | Adjust volume (0.0–1.0) |

### Clips (4)
| Command | What It Does |
|---------|-------------|
| `trim` | Change clip in/out points (source_start, source_end) |
| `set_clip_volume` | Adjust clip audio volume |
| `mute_clip` | Toggle clip audio mute |
| `trim_silence` | Detect & remove silent segments |

### Effects & Transitions (3)
| Command | What It Does |
|---------|-------------|
| `add_zoom` | Add zoom in/out effect with timing & intensity |
| `add_filter` | Add visual filter (grayscale, sepia, vintage, warm, cool, blur, vignette) |
| `add_transition` | Add scene transition (fade, dissolve, wipe_left, wipe_right) |

### Detected Elements (1)
| Command | What It Does |
|---------|-------------|
| `replace_element` | Replace detected on-screen element with new content/overlay |

---

## Rendering & Effects

### Dual preview system:
| Layer | Technology | Speed | Used For |
|-------|-----------|-------|----------|
| **CSS Preview** | Browser CSS filters + positioned divs | Instant | Live editing feedback in video player |
| **MoviePy Render** | Python PIL/numpy per-frame transforms | Seconds–minutes | Final export and scene previews |

### Supported Effects
| Effect | CSS Preview | MoviePy Render |
|--------|------------|----------------|
| Grayscale | `grayscale()` | `fl_image` blackwhite |
| Blur | `blur(Npx)` | PIL GaussianBlur per frame |
| Brightness | `brightness()` | MoviePy `colorx` |
| Contrast | `contrast()` | Per-frame numpy transform |
| Sepia | `sepia()` | RGB matrix transform |
| Vintage | `sepia() + contrast()` | Sepia + contrast combined |
| Warm | `sepia() + saturate()` | R/G/B channel shift |
| Cool | `saturate() + hue-rotate()` | R/B channel shift |
| Zoom | — (render only) | PIL resize + crop per frame |
| Vignette | CSS radial-gradient overlay | — (preview only) |

### Video render pipeline:
```
Per scene:
  build_base_clip → apply_effects → apply_text_overlays → apply_image_overlays → apply_scene_audio
Then:
  concatenate_with_transitions (fade crossfade between scenes) → apply_global_audio → write MP4
```

### Audio mixing:
- Global tracks: background music, extracted voiceover
- Per-scene tracks: AI-generated voiceover, SFX
- Per-clip: volume control, mute toggle
- Auto fade in/out on audio tracks

---

## All 30 API Endpoints

### Project Management (4)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `POST` | `/api/project/create` | Upload button | Streams file to disk, creates project, probes video, starts background auto-processing |
| `GET` | `/api/project/{id}` | Editor load | Returns project metadata (name, source_path, source_type, created_at) |
| `GET` | `/api/project/{id}/processing-status` | 2s poll | Returns {status: idle/processing/done/error, message} |
| `POST` | `/api/project/{id}/extract-audio` | Manual trigger | FFmpeg extracts audio track → returns audio URL |

### Intent (1)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `POST` | `/api/intent` | Chat send | Intent Agent (GPT-4o) → Command Planner (GPT-4o) → returns CommandBatch or clarification question |

### Timeline (5)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `GET` | `/api/timeline/{id}` | Editor load + refresh | Returns full timeline.json (scenes, overlays, audio, effects, version) |
| `POST` | `/api/timeline/apply` | Approve button | Timeline Agent applies command batch → returns updated timeline + version |
| `POST` | `/api/timeline/undo` | Undo button | Restores previous version from timeline_history snapshot |
| `POST` | `/api/timeline/generate-narration` | AI Generate button | GPT-4o multimodal writes narration → TTS → auto-subtitles → voiceover track |
| `POST` | `/api/timeline/detect-content` | Auto or manual | GPT-4o Vision analyzes scene frames → returns DetectedElement[] |

### Preview (2)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `POST` | `/api/preview/generate` | Preview button | Starts background MoviePy render (single scene or full) → returns task_id |
| `GET` | `/api/preview/status/{id}` | Poll | Returns {status, progress_percent, preview_url} |

### Render / Export (2)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `POST` | `/api/render/export` | Export button | Full-quality render with all effects, transitions, audio → returns task_id |
| `GET` | `/api/render/status/{id}` | Poll | Returns {status, progress_percent, export_url} — auto-downloads when ready |

### Manuscript Pipeline (16)
| Method | Path | Trigger | What Happens |
|--------|------|---------|------|
| `POST` | `/api/manuscript/{id}/upload-pdf` | PDF upload | PyPDF2 extract → auto-start Stage 1 |
| `POST` | `/api/manuscript/{id}/start` | Paste text | Start pipeline with raw manuscript text |
| `GET` | `/api/manuscript/{id}` | Pipeline panel | Get full pipeline state (all stages) |
| `PATCH` | `/api/manuscript/{id}/sections/{sid}` | Edit section | Update title, content, notes |
| `POST` | `/api/manuscript/{id}/sections/reorder` | Drag-reorder | Reorder section list |
| `POST` | `/api/manuscript/{id}/sections/approve` | Approve button | Lock sections → GPT-4o generates summaries |
| `PATCH` | `/api/manuscript/{id}/summaries/{sid}` | Edit summary | Update summary text, key points, duration, tone |
| `POST` | `/api/manuscript/{id}/summaries/regenerate/{sid}` | Re-roll button | GPT-4o regenerates one summary |
| `POST` | `/api/manuscript/{id}/summaries/approve` | Approve button | Lock summaries → GPT-4o generates blueprints |
| `PATCH` | `/api/manuscript/{id}/blueprints/{bid}` | Edit blueprint | Update narration, on-screen text, duration, visual approach |
| `POST` | `/api/manuscript/{id}/blueprints/regenerate/{bid}` | Re-roll button | GPT-4o regenerates one blueprint |
| `POST` | `/api/manuscript/{id}/blueprints/approve` | Approve button | Lock blueprints → GPT-4o generates visual strategies |
| `PATCH` | `/api/manuscript/{id}/visuals/{vid}` | Edit visuals | Update image prompts, swap approach |
| `POST` | `/api/manuscript/{id}/visuals/regenerate/{vid}` | Re-roll button | GPT-4o regenerates one visual plan |
| `POST` | `/api/manuscript/{id}/visuals/approve` | Approve button | Lock all visual plans |
| `POST` | `/api/manuscript/{id}/finalize` | Finalize button | Build timeline.json from pipeline → redirect to editor |

---

## Frontend Features

### Editor Layout (3-column)
```
┌────────────────┬────────────────────────────┬──────────────────┐
│  LEFT PANEL    │     CENTER PANEL           │  RIGHT PANEL     │
│                │                            │                  │
│ Agent Pipeline │  ┌──────────────────────┐  │ Scene Timeline   │
│ (active phase) │  │   VIDEO PLAYER       │  │ (vertical list)  │
│                │  │   CSS preview of      │  │                  │
│ Manuscript     │  │   overlays + effects  │  │ Per-scene:       │
│ Pipeline Panel │  └──────────────────────┘  │  - Label          │
│ (4-stage HITL) │                            │  - Duration       │
│                │  ┌──────────────────────┐  │  - Play button    │
│                │  │  TABS                │  │  - Select         │
│                │  │  Script | Visuals |  │  │                  │
│                │  │  Audio              │  │                  │
│                │  └──────────────────────┘  │                  │
│                │                            │                  │
│                │  ┌──────────────────────┐  │                  │
│                │  │  CHAT INPUT          │  │                  │
│                │  │  NL editing commands │  │                  │
│                │  └──────────────────────┘  │                  │
└────────────────┴────────────────────────────┴──────────────────┘
```

### Video Player capabilities:
- Real-time CSS overlay rendering (text, images, filters, vignette)
- Scene boundary tracking — auto-seeks to scene start, auto-pauses at scene end
- Scene-relative scrubber showing in/out points
- Audio sync with voiceover/SFX tracks
- Keyboard shortcuts: Space (play/pause), Ctrl+Z (undo)

### Suggestion Panel (HITL review):
Shows every AI-generated command before execution:
- Human-readable label with category icon
- Detail description (font, size, time range, etc.)
- Confidence bar (90%+ green, 60-90% yellow, <60% red with warning)
- Approve / Reject buttons per batch

### Additional features:
- **Undo/Redo**: Full version history with snapshots (capped at 50)
- **Export settings**: Custom resolution, FPS, format (MP4)
- **Auto-download**: Exported video downloads automatically when render completes
- **Agent status**: Real-time indicator of which agent is active
- **Generate All TTS**: Bulk-generate narration + voiceover for all scenes at once
- **Keyboard shortcuts**: Space = play/pause, Ctrl+Z = undo

---

## Key Design Decisions

| Decision | Why |
|----------|-----|
| **LLMs parse, never mutate** | Intent + Planner use GPT-4o; Timeline Agent is pure deterministic logic → no hallucination in state changes |
| **Human-in-the-loop everywhere** | Every AI suggestion requires explicit approval before touching timeline |
| **Dual preview** | CSS filters for instant feedback, MoviePy for pixel-perfect final render |
| **Streamed uploads** | 1MB chunks to disk → no OOM on large video files |
| **Version history** | Every mutation creates a snapshot → full undo support |
| **Timeout + retry** | Frontend auto-retries on 502/503/504, 120s timeout on all API calls |
| **Background processing** | Heavy tasks (auto-process, render, export) run as FastAPI BackgroundTasks |
| **Transcript-based scenes** | Whisper transcribes → GPT-4o splits using real words → narration never hallucinated |
| **4-stage manuscript pipeline** | Each stage has HITL gate → user controls quality at every step |
| **Deterministic command types** | 25 fixed EditCommand types with validation → predictable, testable mutations |
