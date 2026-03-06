# DEVELOPMENT_STEPS.md
# Step-by-Step Implementation Order — StoryHack Agentic Video Editing System

---

## IMPLEMENTATION PHILOSOPHY

Build in layers: foundation first, agents second, UI third, rendering fourth.
Each step must be independently testable before moving to the next.
Do not build the frontend until the backend data contracts are established.
Do not build rendering until the timeline schema is stable.

---

## PHASE 1 — PROJECT FOUNDATION (Steps 1–5)

### Step 1 — Initialize Project Repositories

**Backend:**
```bash
mkdir storyhack-agentic-editor && cd storyhack-agentic-editor
mkdir backend frontend uploads previews exports projects assets docs
cd backend
python -m venv venv && source venv/bin/activate
pip install fastapi uvicorn moviepy openai pydantic python-multipart aiofiles python-dotenv
```

**Frontend:**
```bash
cd ../frontend
npx create-next-app@latest . --typescript --tailwind --app --src-dir
```

**Test:** Backend starts with `uvicorn main:app --reload`. Frontend starts with `npm run dev`.

---

### Step 2 — Implement Pydantic Models

**Files to create:**
- `backend/models/timeline.py` — All timeline schemas (Timeline, Scene, Clip, TextOverlay, ImageOverlay, AudioTrack, Effect, Transition)
- `backend/models/commands.py` — All Edit Command schemas
- `backend/models/intent.py` — IntentObject schema
- `backend/models/responses.py` — API response schemas

**Rules:**
- Match schemas exactly as defined in TIMELINE_STRUCTURE.md and EDIT_COMMANDS.md.
- All fields use correct Python types. Use `Optional[float]` for nullable floats.
- All ID fields are `str` (UUID as string).
- Time fields are `float`.

**Test:** Import all models in Python REPL with no errors. Instantiate one example of each.

---

### Step 3 — Implement Timeline Service

**File:** `backend/services/timeline_service.py`

**Functions to implement:**
```python
def create_timeline(project_id: str, source_document: str) -> Timeline
def load_timeline(project_id: str) -> Timeline
def save_timeline(project_id: str, timeline: Timeline) -> None
def get_timeline_summary(timeline: Timeline) -> dict   # condensed for agent context
def validate_timeline(timeline: Timeline) -> list[str]  # returns list of errors
def increment_version(timeline: Timeline) -> Timeline
def save_version_snapshot(project_id: str, timeline: Timeline) -> None
def get_version(project_id: str, version: int) -> Timeline
```

**Test:** Create a timeline, save it, load it back, assert equality.

---

### Step 4 — Implement Project Router

**File:** `backend/routers/project.py`

**Endpoints:**
```
POST /api/project/create
    - Accepts multipart form data with file upload
    - Creates project directory at PROJECTS_DIR/{project_id}
    - Saves uploaded file to UPLOAD_DIR/{project_id}/
    - Creates initial empty timeline.json
    - Returns: { project_id, project_name, source_file_path }

GET /api/project/{project_id}
    - Returns: { project_id, metadata, timeline_summary }
```

**Test:** Upload a PDF via curl. Verify project directory created. Verify timeline.json created.

---

### Step 5 — Implement TypeScript Types and API Client

**File:** `frontend/src/lib/types.ts`
- Define TypeScript interfaces for Timeline, Scene, TextOverlay, ImageOverlay, AudioTrack, Effect, Transition, EditCommand, IntentObject, AgentStatus.
- Match all Pydantic model field names exactly.

**File:** `frontend/src/lib/api.ts`
- Implement all API call functions:
```typescript
createProject(file: File): Promise<{project_id: string}>
getProject(projectId: string): Promise<Project>
submitIntent(projectId: string, message: string): Promise<CommandBatch>
applyCommands(projectId: string, batchId: string): Promise<TimelineUpdateResult>
generatePreview(projectId: string, sceneIds: string[]): Promise<{task_id: string}>
getPreviewStatus(taskId: string): Promise<PreviewStatus>
exportVideo(projectId: string, format: string): Promise<{task_id: string}>
getRenderStatus(taskId: string): Promise<RenderStatus>
undoTimeline(projectId: string): Promise<TimelineUpdateResult>
```

**Test:** Call `createProject` from browser devtools. Verify response matches TypeScript type.

---

## PHASE 2 — AGENT IMPLEMENTATION (Steps 6–10)

### Step 6 — Implement OpenAI Service

**File:** `backend/services/openai_service.py`

```python
async def call_gpt4o(system_prompt: str, user_prompt: str, json_mode: bool = True) -> dict
```

- Uses `openai.AsyncOpenAI`.
- If `json_mode=True`: sets `response_format={"type": "json_object"}`.
- Handles API errors with retry (max 2 retries, 1s backoff).
- Returns parsed dict.

**Test:** Call with simple prompt. Verify JSON response.

---

### Step 7 — Implement Intent Agent

**File:** `backend/agents/intent_agent.py`

System prompt must instruct GPT-4o to:
1. Parse the user message into a structured IntentObject.
2. Output ONLY valid JSON matching the IntentObject schema.
3. Set `is_ambiguous: true` if target element cannot be identified.
4. Set `confidence` based on clarity of the request.

```python
async def run_intent_agent(user_message: str, timeline: Timeline) -> IntentObject
```

**Test cases:**
- "Remove the text at 16 seconds" → action: delete, target_type: text, start: 16.0
- "Add zoom from 5 to 8 seconds" → action: add_effect, target_type: effect, start: 5.0, end: 8.0
- "Change the music" → action: replace_audio, target_type: audio
- "Fix it" → is_ambiguous: true

---

### Step 8 — Implement Command Planner Agent

**File:** `backend/agents/command_planner_agent.py`

System prompt must instruct GPT-4o to:
1. Receive IntentObject + timeline.
2. Find matching element in timeline by scanning `scene.text_overlays`, `scene.image_overlays`, etc.
3. Output ONLY valid JSON matching CommandBatch schema.
4. Set `target_id` to the actual UUID from the timeline.
5. Return error if no matching element found.

```python
async def run_command_planner(intent: IntentObject, timeline: Timeline) -> CommandBatch
```

**Test cases:**
- IntentObject for delete text at 16s → finds text_id at 16s → returns delete_text command with correct text_id
- IntentObject for add zoom 5–8s → generates add_zoom command with correct scene_id

---

### Step 9 — Implement Timeline Agent

**File:** `backend/agents/timeline_agent.py`

```python
def apply_command_batch(batch: CommandBatch, timeline: Timeline) -> (Timeline, list[str])
def apply_single_command(command: EditCommand, timeline: Timeline) -> Timeline
def validate_command(command: EditCommand, timeline: Timeline) -> list[str]
def recalculate_scene_times(timeline: Timeline) -> Timeline
```

Implement each command handler:
```python
def handle_delete_text(cmd, timeline) -> Timeline
def handle_add_text(cmd, timeline) -> Timeline
def handle_replace_text(cmd, timeline) -> Timeline
def handle_trim(cmd, timeline) -> Timeline
def handle_add_zoom(cmd, timeline) -> Timeline
def handle_add_filter(cmd, timeline) -> Timeline
def handle_replace_audio(cmd, timeline) -> Timeline
# ... all commands from EDIT_COMMANDS.md
```

**Test cases:**
- Apply delete_text command. Verify text removed from scene.text_overlays.
- Apply add_zoom. Verify effect added to scene.effects.
- Apply command with invalid target_id. Verify error returned, timeline unchanged.

---

### Step 10 — Implement Intent and Timeline Routers

**File:** `backend/routers/intent.py`

```
POST /api/intent
    Body: { project_id, user_message }
    1. Load timeline
    2. Run Intent Agent
    3. If ambiguous: return clarification_question
    4. Run Command Planner Agent
    5. Return command_batch (NOT applied yet)
```

**File:** `backend/routers/timeline.py`

```
POST /api/timeline/apply
    Body: { project_id, batch_id }
    1. Load stored command batch by batch_id
    2. Run Timeline Agent to apply
    3. Save updated timeline
    4. Return affected_scene_ids + new_version

POST /api/timeline/undo
    Body: { project_id }
    1. Load timeline history
    2. Revert to (version - 1)
    3. Save reverted timeline
    4. Return new_version

GET /api/timeline/{project_id}
    Returns current timeline.json
```

**Test:** POST /api/intent with "Remove text at 16 seconds". Verify command batch returned. POST /api/timeline/apply. Verify timeline updated.

---

## PHASE 3 — SPECIALIST AGENTS (Steps 11–14)

### Step 11 — Implement Text Agent

**File:** `backend/agents/text_agent.py`

```python
async def generate_text_content(scene: Scene, tone: str, source_ref: str) -> TextSuggestion
async def rephrase_text(content: str, tone: str) -> TextSuggestion
```

**Test:** Generate text for a scene with tone="formal". Verify output is JSON with suggested_content and confidence.

---

### Step 12 — Implement Audio Agent

**File:** `backend/agents/audio_agent.py`

```python
def detect_silence(audio_path: str) -> list[dict]   # calls FFmpeg silencedetect
async def suggest_audio_params(scene: Scene) -> AudioSuggestion
def validate_audio_file(file_path: str) -> bool
```

**Test:** Run silence detection on a test MP3. Verify regions returned.

---

### Step 13 — Implement Image and Effects Agents

**File:** `backend/agents/image_agent.py`
```python
async def suggest_image_params(scene: Scene, file_path: str) -> ImageSuggestion
def validate_image_file(file_path: str) -> bool
```

**File:** `backend/agents/effects_agent.py`
```python
async def suggest_effect_params(scene: Scene, effect_type: str) -> EffectSuggestion
def validate_effect_bounds(effect: Effect, scene: Scene) -> bool
```

---

### Step 14 — Wire Specialist Agents into Timeline Router

After Timeline Agent applies a command, check if specialist agent is needed:
```python
if command triggers text content change:
    await text_agent.generate_text_content(...)
    update timeline with suggestion
    save timeline
```

---

## PHASE 4 — RENDERING (Steps 15–17)

### Step 15 — Implement Render Service

**File:** `backend/services/render_service.py`

```python
def build_base_clip(scene: Scene) -> VideoClip
def apply_text_overlays(clip: VideoClip, overlays: list[TextOverlay]) -> VideoClip
def apply_image_overlays(clip: VideoClip, overlays: list[ImageOverlay]) -> VideoClip
def apply_effects(clip: VideoClip, effects: list[Effect]) -> VideoClip
def apply_scene_audio(clip: VideoClip, scene: Scene) -> VideoClip
def apply_transition(outgoing: VideoClip, incoming: VideoClip, transition: Transition) -> VideoClip
def apply_global_audio(clip: VideoClip, audio_tracks: list[AudioTrack]) -> VideoClip
def add_watermark(clip: VideoClip, text: str) -> VideoClip
```

**Test:** Build a 5-second black clip with one text overlay. Write to test.mp4. Verify output.

---

### Step 16 — Implement Preview and Render Agents + Routers

**File:** `backend/agents/preview_agent.py` + `backend/routers/preview.py`

```
POST /api/preview/generate
    Body: { project_id, scene_ids, full_preview }
    - Run preview render as background task
    - Return task_id

GET /api/preview/status/{task_id}
    - Return status, progress, preview_url
```

**File:** `backend/agents/render_agent.py` + `backend/routers/render.py`

```
POST /api/render/export
    Body: { project_id, export_format }
    - Validate timeline
    - Run full render as background task
    - Return task_id

GET /api/render/status/{task_id}
    - Return status, progress, export_url
```

**Test:** Trigger preview for one scene. Verify .mp4 file created in /previews/. Watch file in browser.

---

## PHASE 5 — FRONTEND (Steps 17–21)

### Step 17 — Build Upload Page
- Drag-and-drop file upload zone.
- Call `createProject(file)` on upload.
- Redirect to `/editor/{project_id}` on success.

### Step 18 — Build 3-Column Editor Layout
- TopBar with project name, Settings, Export button.
- Left column: AgentPipeline + AgentStatusPanel (static for now).
- Center column: VideoPlayer placeholder + TabBar.
- Right column: SceneTimeline loading from `getProject()`.

### Step 19 — Build Chat Input + Suggestion Panel
- ChatInput posts to `/api/intent`.
- On response: render SuggestionPanel modal with command details.
- Approve → call `/api/timeline/apply`.
- Reject → close modal.

### Step 20 — Build Preview Integration
- After `/api/timeline/apply` success: call `/api/preview/generate`.
- Poll `/api/preview/status/{task_id}` every 2 seconds.
- On complete: update VideoPlayer `src` with preview URL.

### Step 21 — Build Export Flow
- Export button calls `/api/render/export`.
- Poll `/api/render/status/{task_id}` every 2 seconds.
- Show progress bar.
- On complete: show download link.

---

## PHASE 6 — POLISH + BONUS (Steps 22–23)

### Step 22 — Version History, Undo, Confidence Indicators
- Add [↩ Undo] button in TopBar → calls `/api/timeline/undo`.
- Add confidence score display in SuggestionPanel.
- Add source_reference display in SuggestionPanel.
- Add version history panel (optional).

### Step 23 — Bonus: Infographic Editing
- Add image upload support in upload page.
- Add `target_type: 'infographic_region'` handling in Intent Agent.
- Implement basic PIL-based text region replacement in Image Agent.
- Add preview rendering for static image edits.

---

## TESTING CHECKLIST BEFORE DEMO

- [ ] Upload PDF → project created → editor loads
- [ ] "Remove the text at 16 seconds" → suggestion shown → approve → timeline updated → preview generated
- [ ] "Add zoom from 5 to 8 seconds" → suggestion shown → approve → preview shows zoom
- [ ] "Replace the background music" → suggestion shown → approve → audio updated
- [ ] Undo works → reverts to previous timeline version
- [ ] Export Video → renders full video → download link works
- [ ] Editing Scene 2 does NOT regenerate Scene 1 or Scene 3
- [ ] Ambiguous request "Fix it" → clarification question shown
- [ ] Invalid request (non-existent time) → clear error shown
