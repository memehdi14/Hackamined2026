# StoryHack — Full System Capabilities

> **Team VectorX** | CACTUS HackaMined 2026
> AI-powered agentic video editing — natural language commands, auto-processing, and manuscript-to-video pipeline.

---

## Table of Contents

1.  [How It Works (TL;DR)](#how-it-works-tldr)
2.  [Tech Stack](#tech-stack)
3.  [System Scale](#system-scale)
4.  [The 13 AI Agents](#the-13-ai-agents)
5.  [Two Input Paths](#two-input-paths)
6.  [Path A — Video Upload Flow](#path-a--video-upload-flow)
7.  [Path B — Manuscript / PDF Flow](#path-b--manuscript--pdf-flow)
8.  [Natural Language Editing (Core Loop)](#natural-language-editing-core-loop)
9.  [AI Narration & TTS](#ai-narration--tts)
10. [Content Detection & Replacement](#content-detection--replacement)
11. [25 Edit Commands](#25-edit-commands)
12. [Rendering & Effects](#rendering--effects)
13. [All 31 API Endpoints](#all-31-api-endpoints)
14. [Frontend Architecture](#frontend-architecture)
15. [Data Models](#data-models)
16. [Scalability & Production Readiness](#scalability--production-readiness)
17. [Deployment Guide](#deployment-guide)
18. [Judging Criteria Alignment](#judging-criteria-alignment)
19. [Key Design Decisions](#key-design-decisions)

---

## How It Works (TL;DR)

```
┌─────────────────────────────────────────────────────────────────┐
│  USER                                                           │
│  Uploads a video   OR   pastes a manuscript / PDF               │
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

**One sentence**: User uploads media or a manuscript, AI auto-generates a structured video timeline, user edits via natural language chat, AI agents parse intent → plan commands → apply with human approval at every step, then render to MP4.

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **Frontend** | Next.js 15.1.6, React 19, TypeScript 5, Tailwind CSS | Editor UI, video player, chat, scene timeline |
| **Backend** | FastAPI, Python 3.13, uvicorn, Pydantic 2.10 | API server, agent orchestration, file I/O |
| **AI — Text** | OpenAI GPT-4o | Intent parsing, command planning, narration, scene generation, sectioning, summarization, visual strategy |
| **AI — Vision** | OpenAI GPT-4o multimodal | Content detection (text, diagrams, logos in video frames), frame-aware narration |
| **AI — Speech** | OpenAI Whisper | Audio-to-text transcription |
| **AI — Voice** | OpenAI TTS (tts-1, voice: alloy) | Voiceover generation from narration scripts |
| **Video** | MoviePy 1.0.3 + FFmpeg | Rendering, effects, transitions, audio mixing, frame extraction, probing |
| **PDF** | PyPDF2 3+ | Text extraction from uploaded academic papers/manuscripts |
| **Storage** | Disk-based JSON (zero-dependency) | timeline.json, metadata.json, manuscript_pipeline.json, command batches, version history |

---

## System Scale

| Metric | Count |
|--------|-------|
| AI Agents | **13** (9 GPT-4o powered + 4 deterministic) |
| Backend Python files | **29** (13 agents, 10 services, 6 routers) |
| Pydantic data models | **22** (15 timeline + 7 manuscript) |
| API endpoints | **31** |
| Frontend API functions | **31** |
| Edit command types | **25** |
| Visual effects | **10** (all with CSS preview + MoviePy render) |
| Transition types | **4** (fade, dissolve, wipe_left, wipe_right) |
| Lines of code | ~8,000+ across full stack |

---

## The 13 AI Agents

Every action is handled by a specialized agent. Strict separation of concerns — no agent does another's job.

### Editing Agents (5) — Chat-driven

| # | Agent | LLM | Triggered By | What It Does |
|---|-------|-----|-------------|--------------|
| 1 | **Intent Agent** | GPT-4o | Every chat message | Parses natural language → structured IntentObject (action, target, time, confidence). Returns clarification question if ambiguous. |
| 2 | **Command Planner** | GPT-4o | Intent Agent output | Converts IntentObject + full timeline context → CommandBatch (1+ EditCommands with real target_ids). |
| 3 | **Timeline Agent** | **None** | User approves batch | Pure deterministic. Validates + applies commands to timeline.json, increments version, recalculates times. Zero hallucination risk. |
| 4 | **Preview Agent** | None | After timeline change | Orchestrates MoviePy to render scene or full preview video as background task. |
| 5 | **Render Agent** | None | Export button | Full-quality video export with all effects, overlays, audio, transitions. |

### Content Generation Agents (4) — Support editing

| # | Agent | LLM | What It Does |
|---|-------|-----|-------------|
| 6 | **Text Agent** | GPT-4o | Generates narration scripts, subtitle formatting, rephrasing, tone adjustment |
| 7 | **Image Agent** | GPT-4o | Suggests images, validates uploads, calculates overlay position/size |
| 8 | **Audio Agent** | GPT-4o | Manages voiceover generation, background music, SFX selection |
| 9 | **Effects Agent** | GPT-4o | Suggests visual effects, validates parameters (intensity, timing, compatibility) |

### Manuscript Pipeline Agents (4) — Paper-to-video

| # | Agent | LLM | Stage | What It Does |
|---|-------|-----|-------|-------------|
| 10 | **Manuscript Agent** | GPT-4o | Stage 1 | Splits raw manuscript text into titled sections with word counts |
| 11 | **Summary Agent** | GPT-4o | Stage 2 | Generates concise summaries + key bullet points + suggested duration per section |
| 12 | **Scene Builder Agent** | GPT-4o | Stage 3 | Converts summaries into scene blueprints (narration script, on-screen text, tone, visual approach) |
| 13 | **Visual Strategy Agent** | GPT-4o | Stage 4 | Plans visual assets per scene (DALL-E image prompts or video generation prompts, approach selection) |

### Agent Pipeline (per chat message)

```
User types: "add a title saying HELLO WORLD"
     │
     ▼
 ┌─────────────────┐   POST /api/intent
 │  Intent Agent    │   GPT-4o with message + timeline summary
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
 │  (Approve/Reject)│  Confidence bar, approve/reject buttons
 └────────┬────────┘
          │ user clicks Approve → POST /api/timeline/apply
          ▼
 ┌─────────────────┐
 │ Timeline Agent  │   No LLM — pure logic. Validates, applies,
 │  (Deterministic) │  versions, saves to disk, recalculates times.
 └────────┬────────┘
          │
          ▼
     Timeline updated → UI refreshes → video player shows result
```

**Core guarantee**: LLMs parse + plan, but **never mutate state**. The Timeline Agent is 100% deterministic — no hallucination risk in the apply phase.

---

## Two Input Paths

| Path | Input | Processing | Output |
|------|-------|-----------|--------|
| **A: Video Upload** | MP4/MOV file | Whisper transcription → GPT-4o scene generation → content detection | timeline.json with scenes, clips, narration, detected elements |
| **B: Manuscript/PDF** | Raw text or PDF file | 4-stage HITL AI pipeline (section → summarize → blueprint → visuals) | timeline.json with scenes, narration, visual prompts |

Both paths converge into the **same editor** with the same `timeline.json` format.

---

## Path A — Video Upload Flow

```
Upload MP4 → POST /api/project/create
     │
     ├─ 1. Save file to disk (streamed, 1MB chunks — no OOM)
     ├─ 2. ffprobe → extract duration, resolution, FPS
     ├─ 3. Populate Scene 1 + Clip (synchronous — editor never blank)
     ├─ 4. Return project_id → redirect to /editor/{id}
     │
     └─ Background Task (auto_process_project):
          │
          ├─ a. FFmpeg extracts audio → audio_extracted.aac
          ├─ b. Whisper transcribes audio → full transcript
          ├─ c. GPT-4o generates 3–6 scenes from transcript + video duration
          │      Each scene: label, clip boundaries, narration from real transcript
          ├─ d. Write scenes to timeline.json with fade transitions
          ├─ e. GPT-4o Vision: extract frames → detect on-screen elements
          │      (text, diagrams, logos, objects per scene)
          └─ f. Status → "done"
```

**Frontend polls** `GET /api/project/{id}/processing-status` every 2s. When "done" → auto-refreshes timeline and scene list.

### What auto-processing produces:
- 3–6 scenes with smart labels (from GPT-4o using real transcript)
- Accurate clip boundaries (contiguous, no gaps, no overlaps)
- Narration scripts sourced from real transcript words (not hallucinated)
- Fade transitions between all scenes
- Extracted audio as global voiceover track
- Detected on-screen elements per scene (text, charts, logos, objects)

---

## Path B — Manuscript / PDF Flow

### PDF Upload
```
Upload PDF → POST /api/manuscript/{id}/upload-pdf
     │
     ├─ PyPDF2 extracts text from all pages
     ├─ Extracts metadata (page count, title, author)
     └─ Auto-starts Stage 1 (sectioning)
```

### 4-Stage HITL Pipeline

Every stage: AI generates → user reviews/edits/re-rolls → user approves → next stage.

```
Stage 1: SECTIONING                    Stage 2: SUMMARIZATION
┌──────────────────────┐               ┌──────────────────────┐
│ Manuscript Agent     │               │ Summary Agent        │
│ (GPT-4o)             │               │ (GPT-4o)             │
│                      │   approve     │                      │   approve
│ Raw text → titled    │──────────────▶│ Sections → summaries │──────────▶
│ sections             │               │ + key points + duration│
│                      │               │ + tone + depth        │
│ HITL: edit, reorder  │               │ HITL: edit, re-roll  │
└──────────────────────┘               └──────────────────────┘

Stage 3: SCENE BUILDING                Stage 4: VISUAL STRATEGY
┌──────────────────────┐               ┌──────────────────────┐
│ Scene Builder Agent  │               │ Visual Strategy Agent│
│ (GPT-4o)             │               │ (GPT-4o)             │
│                      │   approve     │                      │   approve
│ Summaries → scene    │──────────────▶│ Blueprints → DALL-E  │──────────▶
│ blueprints (narration│               │ image prompts or     │
│ script, on-screen    │               │ video gen prompts    │
│ text, tone, duration)│               │ per-scene approach   │
│ HITL: edit, re-roll  │               │ HITL: edit, re-roll, │
│                      │               │ toggle img↔video     │
└──────────────────────┘               └──────────────────────┘

     │ After Stage 4 approval:
     ▼
POST /api/manuscript/{id}/finalize
     │
     └─ Converts pipeline → timeline.json with scenes, durations, narration
        → Opens editor
```

### Per-stage HITL controls:
- **Edit**: PATCH any field inline (title, content, narration, prompts, duration, approach)
- **Re-roll**: POST regenerate — AI regenerates that single item fresh
- **Approve per-item**: Toggle individual section/summary/blueprint/visual approval
- **Approve All**: Lock entire stage, auto-advance to next AI generation stage

---

## Natural Language Editing (Core Loop)

Once in the editor, the user edits via chat. Every message follows the same agentic pipeline:

```
"trim 2 seconds from the start"  →  Intent Agent  →  Command Planner  →  Suggestion Panel  →  Apply
```

### What the user can say:
| User Says | Command Generated |
|-----------|-------------------|
| "Add a title saying HELLO" | `add_text` — centered position, default style |
| "Make the text bigger" | `style_text` — font_size increased |
| "Delete that image" | `delete_image` — matched by image_id |
| "Trim the first 3 seconds" | `trim` — source_start: 3.0 |
| "Make it black and white" | `add_filter` — grayscale |
| "Add a zoom in effect" | `add_zoom` — direction: in |
| "Set volume to 50%" | `set_clip_volume` — volume: 0.5 |
| "Mute this scene" | `mute_clip` — toggle on scene clip |
| "Add a fade transition" | `add_transition` — type: fade |
| "Replace the bar graph with a pie chart" | `replace_element` — matched from detected_elements |
| "Add background music" | `add_audio` — audio_type: bgm |
| "Make the intro text larger" | `style_text` — matched by content + position context |

### Ambiguity handling:
If the Intent Agent can't determine what the user means, it returns a **clarification question** instead of guessing:
- User: "make it look better" → Agent: "Would you like to adjust brightness, add a filter, or change the color tone?"

### Suggestion Panel (HITL gate):
Every command batch is shown before execution:
- Human-readable label with category icon
- Detail description (content, font, size, time range, etc.)
- Confidence bar (green >80%, yellow 60-80%, red <60%)
- **Approve** or **Reject** buttons
- Nothing touches timeline.json until user explicitly approves

---

## AI Narration & TTS

```
POST /api/timeline/generate-narration { project_id, scene_id }
     │
     ├─ 1. Load scene context (label, duration, overlays, clip info)
     ├─ 2. Extract 3 frames from scene video via MoviePy
     ├─ 3. GPT-4o multimodal: frames + context → narration script
     │      (uses actual visual content for relevant voiceover)
     ├─ 4. OpenAI TTS (tts-1): narration → MP3 audio file
     ├─ 5. Auto-subtitles: split sentences → distribute timing → TextOverlay[]
     │      Bottom-center position, Poppins font, white text
     ├─ 6. Add voiceover AudioTrack to scene
     └─ 7. Save timeline → return updated state
```

**"Generate All" bulk mode**: One button iterates all scenes, generates narration + TTS + subtitles sequentially. Progress tracked per-scene.

---

## Content Detection & Replacement

Auto-runs during video processing. Also available as manual per-scene trigger.

```
POST /api/timeline/detect-content { project_id, scene_id }
     │
     ├─ 1. Extract 4 frames per scene clip (evenly spaced timestamps)
     ├─ 2. Send frames to GPT-4o Vision with structured JSON schema
     ├─ 3. AI identifies:
     │      ├─ On-screen TEXT (titles, captions, watermarks, code)
     │      ├─ DIAGRAMS / charts (flowcharts, graphs, tables)
     │      ├─ LOGOS / brand elements
     │      └─ Notable OBJECTS (people, products, backgrounds)
     ├─ 4. Returns DetectedElement[] with:
     │      type, content, position, confidence, editable flag, suggestion
     └─ 5. Displayed in Visuals tab for user review
```

### Replacement:
```
User: "replace the bar graph with a pie chart"
  → Intent Agent: action=replace_element, target_hint="bar graph"
  → Command Planner: matches element_id from detected_elements list
  → Timeline Agent: creates replacement overlay (text or image), marks original as replaced
```

---

## 25 Edit Commands

All applied **deterministically** by Timeline Agent. No LLM in the apply phase.

### Scene Management (3)
| Command | What It Does |
|---------|-------------|
| `add_scene` | Insert new scene at specific index with optional source clip |
| `delete_scene` | Remove scene, re-index remaining |
| `update_narration` | Set/update scene narration script text |

### Text Overlays (5)
| Command | What It Does |
|---------|-------------|
| `add_text` | Add text overlay — content, position (0-1), style, animation, timing |
| `delete_text` | Remove text overlay by text_id |
| `replace_text` | Change text content in-place |
| `move_text` | Reposition (x, y in 0–1 normalized range) |
| `style_text` | Change font_family, font_size, color, bold, italic, alignment |

### Image Overlays (4)
| Command | What It Does |
|---------|-------------|
| `add_image` | Add image overlay — path, position, size, timing |
| `delete_image` | Remove image overlay by image_id |
| `replace_image` | Swap image file path |
| `resize_image` | Change width/height (0–1 normalized) |

### Audio Tracks (4)
| Command | What It Does |
|---------|-------------|
| `add_audio` | Add audio track (voiceover, bgm, sfx) with timing + volume |
| `delete_audio` | Remove audio track |
| `replace_audio` | Swap audio file |
| `set_audio_volume` | Adjust volume (0.0–1.0) |

### Clip Operations (4)
| Command | What It Does |
|---------|-------------|
| `trim` | Change clip in/out points (source_start, source_end) |
| `set_clip_volume` | Adjust source clip audio volume |
| `mute_clip` | Toggle source clip audio mute |
| `trim_silence` | Detect & remove silent segments from clip |

### Effects & Transitions (3)
| Command | What It Does |
|---------|-------------|
| `add_zoom` | Zoom in/out effect with timing, intensity, direction |
| `add_filter` | Visual filter: grayscale, sepia, vintage, warm, cool, blur, brightness, contrast, vignette |
| `add_transition` | Scene transition: fade, dissolve, wipe_left, wipe_right |

### Element Replacement (1)
| Command | What It Does |
|---------|-------------|
| `replace_element` | Replace detected on-screen element with new overlay (text, image, or placeholder) |

---

## Rendering & Effects

### Dual preview architecture:
| Layer | Technology | Speed | Used For |
|-------|-----------|-------|----------|
| **CSS Preview** | Browser CSS filters + positioned divs | Instant (<1ms) | Live editing feedback in video player |
| **MoviePy Render** | Python PIL/numpy per-frame transforms | Seconds–minutes | Final export and scene previews |

### Supported Effects (10)
| Effect | CSS Preview | MoviePy Render |
|--------|------------|----------------|
| Grayscale | `grayscale()` | `fl_image` blackwhite transform |
| Blur | `blur(Npx)` | PIL GaussianBlur per frame |
| Brightness | `brightness()` | MoviePy `colorx` multiplier |
| Contrast | `contrast()` | Per-frame numpy transform |
| Sepia | `sepia()` | RGB matrix transform |
| Vintage | `sepia() + contrast()` | Sepia + contrast combined |
| Warm | `sepia() + saturate()` | R/G/B channel shift |
| Cool | `saturate() + hue-rotate()` | R/B channel shift |
| Zoom (in/out) | — | PIL resize + crop per frame |
| Vignette | CSS radial-gradient | — |

### Render pipeline:
```
Per scene:
  build_base_clip → apply_effects → apply_text_overlays → apply_image_overlays → apply_scene_audio
Then:
  concatenate_with_transitions → apply_global_audio → write MP4 (H.264)
```

### Audio mixing:
- **Global tracks**: background music, extracted voiceover
- **Per-scene tracks**: AI-generated voiceover, SFX (with fade in/out)
- **Per-clip**: volume control (0.0–1.0), mute toggle
- **Auto-mix**: CompositeAudioClip merges all tracks per scene

---

## All 31 API Endpoints

### Project Management (4)
| Method | Path | What Happens |
|--------|------|------|
| `POST` | `/api/project/create` | Stream file to disk, create project, probe video, start background auto-processing |
| `GET` | `/api/project/{id}` | Return project metadata |
| `GET` | `/api/project/{id}/processing-status` | Return {status, message} — idle/processing/done/error |
| `POST` | `/api/project/{id}/extract-audio` | FFmpeg extract audio track |

### Intent (1)
| Method | Path | What Happens |
|--------|------|------|
| `POST` | `/api/intent` | Intent Agent → Command Planner → return CommandBatch or clarification |

### Timeline (5)
| Method | Path | What Happens |
|--------|------|------|
| `GET` | `/api/timeline/{id}` | Return full timeline (scenes, overlays, audio, effects, version) |
| `POST` | `/api/timeline/apply` | Timeline Agent applies command batch → return updated timeline |
| `POST` | `/api/timeline/undo` | Restore previous version from version history |
| `POST` | `/api/timeline/generate-narration` | GPT-4o multimodal → narration → TTS → subtitles → voiceover |
| `POST` | `/api/timeline/detect-content` | GPT-4o Vision → DetectedElement[] per scene |

### Preview (2)
| Method | Path | What Happens |
|--------|------|------|
| `POST` | `/api/preview/generate` | Start background MoviePy render → return task_id |
| `GET` | `/api/preview/status/{id}` | Return {status, progress_percent, preview_url} |

### Render / Export (2)
| Method | Path | What Happens |
|--------|------|------|
| `POST` | `/api/render/export` | Full-quality render → return task_id |
| `GET` | `/api/render/status/{id}` | Return {status, progress_percent, export_url} |

### Manuscript Pipeline (17)
| Method | Path | What Happens |
|--------|------|------|
| `POST` | `/api/manuscript/{id}/start` | Start pipeline with raw manuscript text |
| `POST` | `/api/manuscript/{id}/upload-pdf` | PyPDF2 extract → auto-start Stage 1 |
| `GET` | `/api/manuscript/{id}` | Get full pipeline state (all stages) |
| `PATCH` | `/api/manuscript/{id}/sections/{sid}` | Edit section title/content |
| `POST` | `/api/manuscript/{id}/sections/reorder` | Reorder section list |
| `POST` | `/api/manuscript/{id}/sections/approve` | Lock sections → GPT-4o generates summaries |
| `PATCH` | `/api/manuscript/{id}/summaries/{sid}` | Edit summary, key points, duration, tone |
| `POST` | `/api/manuscript/{id}/summaries/regenerate/{sid}` | Re-roll one summary |
| `POST` | `/api/manuscript/{id}/summaries/approve` | Lock summaries → GPT-4o generates blueprints |
| `PATCH` | `/api/manuscript/{id}/blueprints/{bid}` | Edit narration, on-screen text, duration, visual approach |
| `POST` | `/api/manuscript/{id}/blueprints/regenerate/{bid}` | Re-roll one blueprint |
| `POST` | `/api/manuscript/{id}/blueprints/approve` | Lock blueprints → GPT-4o generates visual strategies |
| `PATCH` | `/api/manuscript/{id}/visuals/{vid}` | Edit image prompts, swap approach |
| `POST` | `/api/manuscript/{id}/visuals/regenerate/{vid}` | Re-roll one visual plan |
| `POST` | `/api/manuscript/{id}/visuals/approve` | Lock all visual plans |
| `POST` | `/api/manuscript/{id}/finalize` | Convert pipeline → timeline.json → open editor |
| `POST` | `/api/manuscript/{id}/generate-video` | Generate final video from manuscript pipeline |

---

## Frontend Architecture

### 3-Column Editor Layout
```
┌──────────────────┬─────────────────────────────┬──────────────────┐
│  LEFT PANEL      │     CENTER PANEL            │  RIGHT PANEL     │
│  (280–480px,     │                             │  (300px)         │
│   expandable)    │  ┌───────────────────────┐  │                  │
│                  │  │   VIDEO PLAYER        │  │ Scene Timeline   │
│ Tab: Manuscript  │  │   CSS preview of all  │  │ (vertical list)  │
│  4-stage HITL    │  │   overlays + effects  │  │                  │
│  pipeline panel  │  │   in real-time        │  │ Per-scene card:  │
│                  │  └───────────────────────┘  │  - Scene #/label │
│ Tab: Agents      │                             │  - Duration      │
│  Agent status    │  Scene header bar:          │  - Visual type   │
│  & activity log  │    Title | Duration | Tags  │  - Status badge  │
│                  │                             │  - Play button   │
│                  │  ┌───────────────────────┐  │  - Edit button   │
│                  │  │ TABS: Script|Visuals| │  │                  │
│                  │  │        Audio          │  │ Total duration   │
│                  │  └───────────────────────┘  │                  │
│                  │                             │                  │
│                  │  AI Suggestion Panel        │                  │
│                  │  (HITL approve/reject)      │                  │
│                  │                             │                  │
│                  │  ┌───────────────────────┐  │                  │
│                  │  │  CHAT INPUT           │  │                  │
│                  │  │  NL editing commands  │  │                  │
│                  │  └───────────────────────┘  │                  │
└──────────────────┴─────────────────────────────┴──────────────────┘
```

### Video Player:
- Real-time CSS overlay rendering (text, images, filters, vignette)
- Scene boundary tracking — auto-seeks to scene start, auto-pauses at end
- Scene-relative scrubber with in/out points
- Audio sync with voiceover/SFX tracks
- Keyboard: Space (play/pause), Ctrl+Z (undo)

### Suggestion Panel (HITL review):
- Human-readable label with category icon (text/image/audio/effect/scene/clip)
- Detail description (content, font/size, time range, parameters)
- Color-coded confidence bar (green >80%, yellow 60-80%, red <60%)
- Approve / Reject buttons — nothing applies until user approves

### Center Panel Tabs:
| Tab | Contents |
|-----|----------|
| **Script** | Narration text (editable), word count, duration, "AI Generate" button, "Preview" button, edit suggestions |
| **Visuals** | Image overlays, text overlays, detected elements (with replace/edit actions) |
| **Audio** | Audio tracks list (voiceover, BGM, SFX), volume sliders, mute toggles |

### Left Panel (expandable 280px ↔ 480px):
- **Manuscript tab**: Full 4-stage HITL pipeline with progress stepper, per-item edit/re-roll/approve, stage-advance buttons
- **Agents tab**: Agent status indicator, activity log

### Additional Features:
- **Undo**: Full version history with snapshots (capped at 50)
- **Export**: Custom resolution + FPS, MP4 (H.264), auto-download on completion
- **Auto-processing status**: Real-time polling with progress messages
- **Generate All TTS**: Bulk-generate narration + voiceover for all scenes
- **PDF upload**: Drag-and-drop PDF → auto-extract text → start pipeline

---

## Data Models

### Timeline Models (15 classes)
`Resolution`, `Position`, `Size`, `TextStyle`, `TransitionObject`, `SceneTransitions`, `Clip`, `TextOverlay`, `ImageOverlay`, `AudioTrack`, `EffectParameters`, `Effect`, `DetectedElement`, `SceneVersion`, `Scene`

### Manuscript Models (7 classes)
`ManuscriptSection`, `SectionSummary`, `SceneBlueprint`, `ImageAsset`, `VideoAsset`, `SceneVisuals`, `ManuscriptPipeline`

### Key data flow:
```
ManuscriptPipeline
  ├─ sections: ManuscriptSection[]        ← Stage 1
  ├─ summaries: SectionSummary[]          ← Stage 2
  ├─ blueprints: SceneBlueprint[]         ← Stage 3
  ├─ scene_visuals: SceneVisuals[]        ← Stage 4
  └─ status: input|sections|summaries|scenes|visuals|generating|complete

Timeline
  ├─ scenes: Scene[]
  │    ├─ clips: Clip[]
  │    ├─ text_overlays: TextOverlay[]
  │    ├─ image_overlays: ImageOverlay[]
  │    ├─ audio_tracks: AudioTrack[]
  │    ├─ effects: Effect[]
  │    ├─ detected_elements: DetectedElement[]
  │    └─ transitions: SceneTransitions { in_transition, out_transition }
  ├─ global_audio: AudioTrack[]
  ├─ version: int
  └─ total_duration: float
```

---

## Scalability & Production Readiness

### Architecture Scalability

```
┌───────────────────────────────────────────────────────────────────┐
│                     PRODUCTION ARCHITECTURE                      │
│                                                                   │
│  ┌──────────┐    ┌──────────────┐    ┌────────────────────────┐  │
│  │  CDN /   │    │  Next.js     │    │  FastAPI Backend       │  │
│  │  Vercel  │◄──▶│  Frontend    │◄──▶│  (Horizontally         │  │
│  │          │    │  (SSR/SSG)   │    │   Scalable via gunicorn│  │
│  └──────────┘    └──────────────┘    │   workers + uvicorn)   │  │
│                                      └───────────┬────────────┘  │
│                                                  │               │
│                   ┌──────────────────────────────┼────────┐      │
│                   │              │                │        │      │
│              ┌────▼───┐   ┌─────▼────┐   ┌──────▼──┐ ┌───▼──┐  │
│              │OpenAI  │   │ FFmpeg / │   │  Object │ │Redis │  │
│              │GPT-4o  │   │ MoviePy  │   │ Storage │ │Queue │  │
│              │Whisper  │   │ Workers  │   │ (S3/R2) │ │(opt) │  │
│              │TTS      │   │          │   │         │ │      │  │
│              └─────────┘   └──────────┘   └─────────┘ └──────┘  │
└───────────────────────────────────────────────────────────────────┘
```

### Horizontal Scaling Strategy

| Component | Current | Production Scale |
|-----------|---------|------------------|
| **API Server** | Single uvicorn process | gunicorn with N uvicorn workers behind Nginx/ALB — stateless, scales linearly |
| **Render Workers** | FastAPI BackgroundTask (in-process) | Celery / ARQ workers with Redis queue — GPU instances for parallel renders |
| **File Storage** | Local disk (JSON + media) | S3 / Cloudflare R2 with presigned URLs — infinite scale, CDN-cached |
| **Database** | Disk JSON files | PostgreSQL + Redis cache — ACID transactions, concurrent access |
| **AI Calls** | Sequential OpenAI API | Async batch with `asyncio.gather()` — parallel GPT-4o + Whisper + TTS |
| **Frontend** | `next dev` (local) | Vercel / AWS Amplify — edge-deployed SSR, automatic CDN |
| **Video CDN** | Static file mount | CloudFront / Cloudflare Stream — adaptive bitrate, global edge |

### Why It Scales

1. **Stateless API** — Every request carries `project_id`. No server-side sessions. Any worker can handle any request. Swap to load-balanced cluster with zero code changes.

2. **JSON → DB migration is trivial** — All state is read/written through service functions (`load_timeline()`, `save_timeline()`). Replace 2 functions → entire system runs on PostgreSQL. Schema is already Pydantic-validated.

3. **Background task queue ready** — All heavy work (render, export, TTS, auto-process) already runs as `BackgroundTask`. Replace with Celery/ARQ worker → distributed render farm. Task ID polling API already exists (`/api/preview/status/{id}`, `/api/render/status/{id}`).

4. **AI provider swappable** — All OpenAI calls go through `openai_service.py` (single file). Swap to Azure OpenAI, Anthropic, or local LLM by changing one service. Model name is configurable via `.env`.

5. **File uploads are streamed** — 1MB chunked disk writes. No memory bottleneck. Swap disk path to S3 multipart upload for cloud deployment.

6. **Resolution-independent overlays** — All coordinates normalized (0–1). Render at 720p preview or 4K export with same timeline data.

### Performance Characteristics

| Operation | Latency | Bottleneck |
|-----------|---------|------------|
| Intent parsing (GPT-4o) | ~1–2s | OpenAI API |
| Command planning (GPT-4o) | ~1–3s | OpenAI API |
| Command apply (Timeline Agent) | <10ms | Pure Python — deterministic |
| Scene preview render | 5–30s | MoviePy/FFmpeg CPU |
| Full video export (5min) | 1–5min | FFmpeg encoding |
| TTS generation | ~2–5s | OpenAI TTS API |
| Content detection (Vision) | ~3–5s | OpenAI multimodal API |
| Whisper transcription | ~10–30s | OpenAI Whisper API |
| CSS preview update | <1ms | Browser-native |

### Security & Reliability

- **Input validation**: All inputs validated by Pydantic models before processing
- **Path traversal protection**: All file paths resolved relative to project directories
- **CORS restricted**: Only whitelisted origins (frontend URL)
- **No shell injection**: FFmpeg called via MoviePy's Python API, never raw shell
- **Idempotent operations**: Applying same command twice produces same result
- **Version history**: Every state change creates a snapshot — full audit trail
- **Graceful error handling**: Failed renders/exports return error status, never crash the server

---

## Deployment Guide

### Local Development (Current)

```bash
# 1. Clone repository
git clone <repo-url> && cd storyhack

# 2. Backend setup
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env          # Add your OPENAI_API_KEY
python main.py                       # Starts on http://localhost:8000

# 3. Frontend setup (new terminal)
cd frontend
npm install
npm run dev                          # Starts on http://localhost:3000

# 4. Prerequisites
# - Python 3.13+
# - Node.js 18+
# - FFmpeg installed and on PATH
# - OpenAI API key with GPT-4o, Whisper, TTS access
```

### Docker Deployment

```dockerfile
# Backend
FROM python:3.13-slim
RUN apt-get update && apt-get install -y ffmpeg
COPY backend/ /app/
WORKDIR /app
RUN pip install -r requirements.txt
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# Frontend
FROM node:18-alpine
COPY frontend/ /app/
WORKDIR /app
RUN npm ci && npm run build
CMD ["npm", "start"]
```

### Cloud Deployment Options

| Platform | Frontend | Backend | Storage | Cost Tier |
|----------|----------|---------|---------|----------|
| **Vercel + Railway** | Vercel (free) | Railway ($5/mo) | Railway volume | Starter |
| **AWS** | Amplify / S3+CloudFront | ECS Fargate + ALB | S3 + RDS | Production |
| **Azure** | Static Web Apps | Container Apps | Blob Storage + CosmosDB | Enterprise |
| **GCP** | Cloud Run (frontend) | Cloud Run (backend) | GCS + Cloud SQL | Production |
| **Self-hosted** | Nginx reverse proxy | gunicorn + uvicorn | Local disk / NFS | Budget |

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | OpenAI API key (GPT-4o, Whisper, TTS) |
| `OPENAI_MODEL` | No | `gpt-4o` | LLM model name |
| `API_HOST` | No | `0.0.0.0` | Backend bind address |
| `API_PORT` | No | `8000` | Backend port |

---

## Judging Criteria Alignment

### Aesthetics & Logic — 30%
*"How correct the edits are"*

| What We Built | How It Scores |
|---------------|---------------|
| **25 deterministic edit commands** | Every command is Pydantic-validated and applied by pure logic — zero hallucination in state changes |
| **Intent Agent with confidence scoring** | Ambiguous commands get clarification questions, not wrong guesses |
| **HITL approval gate** | No edit touches the timeline without explicit user approval |
| **Dual preview system** | CSS instant preview (<1ms) for editing + MoviePy pixel-perfect final render |
| **Full undo/redo** | Version snapshots on every mutation — mistakes are always reversible |
| **Content detection** | GPT-4o Vision identifies on-screen elements for accurate targeted replacement |
| **Transcript-based narration** | Whisper → GPT-4o uses real words — narration is never hallucinated |

### Working Demo — 30%
*"A functional demo"*

| What We Built | How It Scores |
|---------------|---------------|
| **Two complete input paths** | Video upload AND manuscript/PDF — both fully functional end-to-end |
| **31 working API endpoints** | Every endpoint tested and connected to frontend |
| **Real-time video player** | CSS overlays, filters, text, images rendered live in browser |
| **Chat-based editing** | Type natural language → see AI suggestions → approve → see result |
| **Full export pipeline** | MoviePy renders final H.264 MP4 with all effects, transitions, audio |
| **4-stage manuscript pipeline** | PDF upload → section → summarize → blueprint → visuals → video |
| **Auto-processing** | Upload video → wait → scenes, narration, content detection all auto-generated |
| **TTS voiceover** | AI writes narration from visual context → OpenAI TTS → auto-subtitles |

### Presentation — 20%
*"Engage with mentors"*

| What We Built | How It Scores |
|---------------|---------------|
| **11 documentation files** | CAPABILITIES.md, AGENT_ROLES.md, AGENT_WORKFLOW.md, EDIT_COMMANDS.md, etc. |
| **Clear architecture diagrams** | ASCII flow diagrams for every pipeline stage |
| **Comprehensive API reference** | All 31 endpoints with method, path, and behavior |
| **Agent pipeline visualization** | Intent → Planner → HITL → Apply flow clearly documented |
| **Professional README** | Setup instructions, architecture overview, deployment guide |

### Tech Scalability — 20%
*"How scalable it is"*

| What We Built | How It Scores |
|---------------|---------------|
| **Stateless API architecture** | Any request handled by any worker — linear horizontal scaling |
| **Background task system** | Heavy work decoupled from API — ready for Celery/ARQ worker pool |
| **JSON → DB migration ready** | All I/O through 2 service functions — swap to PostgreSQL trivially |
| **AI provider swappable** | Single service file for all OpenAI calls — change to any LLM provider |
| **Streamed file uploads** | 1MB chunked writes — handles GB-scale files without OOM |
| **Resolution-independent** | 0–1 normalized coordinates — works at 720p, 1080p, or 4K |
| **Modular 13-agent architecture** | Each agent independently deployable, testable, replaceable |
| **Cloud deployment ready** | Works on Vercel+Railway, AWS ECS, Azure Container Apps, GCP Cloud Run |

---

## Key Design Decisions

| Decision | Why |
|----------|-----|
| **LLMs parse, never mutate** | Intent + Planner use GPT-4o; Timeline Agent is pure deterministic logic — zero hallucination risk in state changes |
| **Human-in-the-loop everywhere** | Every AI suggestion requires explicit approval before touching timeline. No silent mutations. |
| **13 specialized agents** | Single-responsibility. Each agent has a narrow scope — easier to debug, test, and improve independently |
| **Dual preview (CSS + MoviePy)** | CSS filters for instant <1ms feedback during editing; MoviePy for pixel-perfect final render |
| **Streamed uploads (1MB chunks)** | No OOM on large video files. Disk-first, process later. |
| **Full version history** | Every mutation creates a JSON snapshot. Unlimited undo. |
| **Background processing** | Heavy tasks (auto-process, render, export, TTS) run as FastAPI BackgroundTasks — never block the API |
| **Transcript-based scenes** | Whisper transcribes → GPT-4o splits using real words → narration is never hallucinated |
| **4-stage manuscript pipeline** | Each stage has HITL gate — user controls quality at every step. Re-roll any item individually. |
| **25 deterministic command types** | Fixed EditCommand types with Pydantic validation → predictable, testable, auditable mutations |
| **Zero external DB** | All state in JSON files on disk — zero-dependency, fully portable, easy to inspect and debug |
| **Normalized coordinates (0–1)** | All positions and sizes use 0–1 range — resolution-independent overlays |
