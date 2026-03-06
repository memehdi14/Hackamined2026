# AI_RULES.md
# System Rules for AI Coding Agent — StoryHack Agentic Video Editing System

---

## 1. ABSOLUTE ARCHITECTURE RULES

### Rule 1.1 — Never Edit Video Directly
- The raw video file MUST NEVER be modified in place.
- All edits operate on the Timeline JSON state only.
- The renderer reads the Timeline JSON and produces output video.
- Direct FFmpeg manipulation of source video is FORBIDDEN.

### Rule 1.2 — Timeline Is the Source of Truth
- All edit state lives in `timeline.json`.
- Every agent reads from and writes to the timeline state only.
- No agent caches or holds partial state outside the timeline.

### Rule 1.3 — Human Approval Is Mandatory Before Any Timeline Mutation
- AI agents MUST suggest edits. They MUST NOT apply edits.
- The frontend must display a confirmation step before any timeline mutation.
- Workflow: `user_request → agent_suggestion → user_approves → timeline_mutates → preview_generated`
- Skipping the approval step is a critical violation.

### Rule 1.4 — No Raw FFmpeg Commands in Agent Output
- Agents produce structured command objects only (see EDIT_COMMANDS.md).
- FFmpeg is called only by the Render Agent and Preview Agent.
- No other agent invokes FFmpeg directly or generates FFmpeg command strings.

### Rule 1.5 — Commands Must Be Deterministic
- Given the same timeline state and command, the output must always be identical.
- No randomness in command parameters unless explicitly seeded.

---

## 2. AGENT BEHAVIOR RULES

### Rule 2.1 — Single Responsibility Per Agent
- Each agent has exactly one domain: intent, planning, timeline, text, image, audio, effects, preview, render.
- No agent performs work outside its defined domain (see AGENT_ROLES.md).

### Rule 2.2 — Agent Communication Is JSON Only
- Agents communicate via structured JSON payloads.
- No agent passes natural language strings to another agent as instruction.

### Rule 2.3 — Intent Agent Always Runs First
- Every user request must be processed by the Intent Agent before any other agent is invoked.
- The Intent Agent output is a structured intent object, not raw text.

### Rule 2.4 — Agents Must Not Hallucinate Timeline Elements
- Agents must only reference timeline elements that exist in the current `timeline.json`.
- Referencing a `clip_id`, `text_id`, `audio_id`, or `effect_id` that does not exist in the timeline is an error.
- Agents must validate element IDs against the timeline before generating commands.

### Rule 2.5 — Traceability Is Required
- Every AI-generated suggestion must include a `source_reference` field.
- Example: `"source_reference": "Section 3.2 of uploaded document"` or `"source_reference": "user_instruction"`
- This enables explainability and citation-grounded generation.

### Rule 2.6 — Confidence Scores Must Be Included
- Every agent suggestion must include a `confidence` field (float 0.0–1.0).
- Low confidence suggestions (< 0.6) must display a warning in the UI.

---

## 3. EDITING RULES

### Rule 3.1 — Scene-Level Isolation
- Editing one scene must NEVER trigger regeneration of other scenes.
- Scene edits are scoped to the target scene's timeline segment only.

### Rule 3.2 — Modular Regeneration Only
- If a user asks to "redo the background music," only the audio track is regenerated.
- Full video regeneration is only allowed if the user explicitly requests it.

### Rule 3.3 — Version History Must Be Maintained
- Every timeline mutation creates a new version entry in `timeline_history[]`.
- The system must support undo by reverting to any previous version.
- Versions are immutable once saved.

### Rule 3.4 — Time References Are in Seconds (Float)
- All time values in commands and timeline are in seconds as floats.
- Example: `16.0`, `10.5`, `5.0`
- No milliseconds, frames, or timecodes unless explicitly converted.

---

## 4. BACKEND RULES

### Rule 4.1 — FastAPI Routes Must Validate Input
- All FastAPI endpoints validate request bodies against defined Pydantic models.
- Malformed requests return HTTP 422 with field-level error messages.

### Rule 4.2 — Asynchronous Processing for Render Tasks
- Preview and Render operations are always async (background tasks).
- They must return a `task_id` immediately and update status via polling endpoint.

### Rule 4.3 — File Paths Are Absolute on Server
- All media references in the timeline use absolute server file paths.
- Frontend never constructs file paths.

### Rule 4.4 — No State in Memory Between Requests
- The backend is stateless between requests.
- Timeline state is persisted to disk (`timeline.json`) and loaded per request.

---

## 5. FRONTEND RULES

### Rule 5.1 — AI Suggestions Are Displayed Before Application
- The frontend must render all agent suggestions in a proposal UI before executing.
- Each suggestion shows: command type, affected element, time range, confidence score, source reference.

### Rule 5.2 — Preview Is Mandatory After Every Timeline Mutation
- After user approves an edit and timeline is mutated, a new preview must be generated automatically.
- The old preview must be invalidated immediately on timeline change.

### Rule 5.3 — Scene Timeline Panel Is Always Visible
- The Scene Timeline panel (right sidebar) must always display the current scene list, durations, and statuses.
- See UI_REQUIREMENTS.md for layout specification.

### Rule 5.4 — Agent Status Panel Must Show Live Status
- The AI Agents panel must display each agent's current status: `Idle | Active | Error`.
- Status updates in real time via polling or WebSocket.

---

## 6. FORBIDDEN PATTERNS

| Pattern | Why Forbidden |
|---|---|
| Directly calling FFmpeg in any agent except Render/Preview Agent | Violates architecture |
| Applying edits without user approval | Violates human-in-loop rule |
| Storing timeline state in frontend memory only | Violates persistence rule |
| Generating commands that reference non-existent timeline IDs | Violates grounding rule |
| Regenerating the full video for a single-scene edit | Violates modular regeneration rule |
| Returning natural language as agent output | Violates structured output rule |
| Skipping traceability/source_reference fields | Violates explainability rule |

---

## 7. TECH STACK CONSTRAINTS

- Frontend: Next.js + React + Tailwind CSS only. No other UI frameworks.
- Backend: FastAPI only. No Flask, Django, or other frameworks.
- Video Processing: FFmpeg + MoviePy only. Called only by Render/Preview Agent.
- AI: OpenAI API only. Model: GPT-4o for intent and command planning.
- Timeline persistence: JSON file on disk. No database required for MVP.
- File uploads: multipart/form-data to FastAPI. Stored in `/uploads/` directory.
