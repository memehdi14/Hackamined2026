# AGENT_WORKFLOW.md
# Agent Interaction Workflow — StoryHack Agentic Video Editing System

---

## 1. PIPELINE OVERVIEW

```
User Request
    ↓
Intent Agent
    ↓ (structured Intent Object)
[STOP if ambiguous → Return clarification question to user]
    ↓
Command Planner Agent
    ↓ (Command Batch)
[STOP → Present suggestion to user for approval]
    ↓ (user approves)
Timeline Agent
    ↓ (timeline.json mutated)
Specialist Agent (Text / Image / Audio / Effects) — if regeneration needed
    ↓
Preview Agent
    ↓ (preview video generated)
[User views preview]
    ↓ (user requests export)
Render Agent
    ↓
Final Export Video
```

---

## 2. STEP-BY-STEP FLOW

### Step 1 — User Submits Request
- User types a natural language instruction in the chat input.
- Frontend sends POST to `/api/intent` with:
```json
{
  "user_message": "Remove the text at 16 seconds",
  "project_id": "proj-001"
}
```

---

### Step 2 — Intent Agent Processes Request
- Backend loads current `timeline.json`.
- Intent Agent receives user message + timeline summary.
- Intent Agent calls OpenAI GPT-4o to parse intent.
- Returns structured Intent Object.

**If `is_ambiguous == true`:**
- Backend returns clarification question to frontend.
- Frontend displays question to user.
- Pipeline halts. Resumes when user answers.

**If `is_ambiguous == false`:**
- Pipeline continues to Step 3.

**Intent Agent Output Example:**
```json
{
  "intent_id": "int-001",
  "action": "delete",
  "target_type": "text",
  "time_reference": { "start": 16.0, "end": null },
  "target_hint": "text overlay near 16 seconds",
  "is_ambiguous": false,
  "clarification_question": null,
  "confidence": 0.97,
  "source_reference": "user_instruction"
}
```

---

### Step 3 — Command Planner Generates Commands
- Command Planner receives the Intent Object and full `timeline.json`.
- Locates matching element: finds `text_id` with `start_time <= 16.0 <= end_time`.
- Generates Edit Command batch.
- Returns command batch to frontend via API response.

**Command Planner Output Example:**
```json
{
  "command_batch": {
    "batch_id": "batch-001",
    "commands": [
      {
        "command_id": "cmd-001",
        "command_type": "delete_text",
        "target_id": "text-003",
        "target_type": "text",
        "parameters": {},
        "source_reference": "user_instruction",
        "confidence": 0.97,
        "generated_by": "command_planner_agent",
        "requires_approval": true
      }
    ],
    "description": "Delete text overlay 'Scene Title' at 16 seconds",
    "requires_approval": true
  }
}
```

---

### Step 4 — Frontend Displays Suggestion for Approval
- Frontend renders the Suggestion Panel showing:
  - Command description
  - Affected element and time range
  - Confidence score
  - Source reference
  - [Approve] and [Reject] buttons
- User must click [Approve] to proceed. Clicking [Reject] discards the batch.

---

### Step 5 — User Approves → Timeline Agent Mutates Timeline
- Frontend sends POST to `/api/timeline/apply` with:
```json
{
  "project_id": "proj-001",
  "batch_id": "batch-001"
}
```
- Timeline Agent validates and applies commands.
- `timeline.json` is updated on disk.
- Version number incremented.
- History entry written.
- Returns list of affected scene IDs.

---

### Step 6 — Specialist Agent Runs (If Needed)
- Specialist agents run only when their domain is affected.

| Condition | Agent Invoked |
|---|---|
| Text content was added or narration changed | Text Agent |
| Image was replaced or added | Image Agent |
| Audio was replaced or added | Audio Agent |
| Effect or filter was added | Effects Agent |
| Scene tone or depth changed | Text Agent |

- Specialist agent returns updated parameters.
- Timeline Agent writes specialist output back to `timeline.json`.

---

### Step 7 — Preview Agent Generates Preview
- Preview Agent receives affected scene IDs.
- Renders only the affected scene(s) at 720p/15fps using MoviePy + FFmpeg.
- Returns preview URL.
- Frontend auto-loads new preview in the video player.

---

### Step 8 — User Reviews Preview
- User watches preview in the central video player.
- User can:
  - Approve and continue editing
  - Request further edits (go back to Step 1)
  - Request full preview (Preview Agent renders all scenes)
  - Click Export Video (go to Step 9)

---

### Step 9 — Render Agent Exports Final Video (On Demand)
- User clicks "Export Video" button.
- Frontend sends POST to `/api/render/export` with:
```json
{
  "project_id": "proj-001",
  "export_format": "mp4"
}
```
- Render Agent runs as background task.
- Returns `task_id`.
- Frontend polls `/api/render/status/{task_id}` every 2 seconds.
- On completion, download link is shown to user.

---

## 3. AGENT COMMUNICATION DATA CONTRACTS

### 3.1 Intent Agent → Command Planner
```json
{
  "intent": { /* Intent Object */ },
  "timeline": { /* Full timeline.json */ }
}
```

### 3.2 Command Planner → Timeline Agent (via user approval)
```json
{
  "approved_command_batch": { /* CommandBatch */ },
  "current_timeline_path": "string"
}
```

### 3.3 Timeline Agent → Preview Agent
```json
{
  "event": "timeline_updated",
  "timeline_path": "string",
  "affected_scene_ids": ["scene-001"],
  "full_preview": false
}
```

### 3.4 Timeline Agent → Specialist Agents
```json
{
  "trigger_reason": "text_added | image_replaced | audio_changed | effect_added | tone_changed",
  "scene_id": "string",
  "scene_context": { /* scene object */ },
  "command_applied": { /* EditCommand */ }
}
```

---

## 4. ERROR HANDLING IN PIPELINE

| Error Stage | Behavior |
|---|---|
| Intent Agent — ambiguous | Return clarification question. Halt pipeline. |
| Intent Agent — API failure | Return generic error to user. Retry once. |
| Command Planner — no matching element | Return "No element found at [time]" to user. Do not proceed. |
| Command Planner — invalid parameters | Return validation error with field details. |
| Timeline Agent — invalid command | Reject command. Do not mutate timeline. Return error. |
| Preview Agent — render failure | Return error with reason. Show last valid preview. |
| Render Agent — export failure | Return error. Allow retry. Do not corrupt timeline. |

---

## 5. PARALLEL AGENT EXECUTION RULES

- Intent Agent and Command Planner run sequentially (planner depends on intent output).
- Multiple Specialist Agents CAN run in parallel if multiple domains are affected by one edit.
- Preview Agent runs after ALL specialist agents complete.
- Render Agent is always isolated. It never runs in parallel with Timeline Agent.

---

## 6. SCENE-LEVEL ISOLATION GUARANTEE

When a user edits Scene 2:
- Only Scene 2's timeline elements are passed to the specialist agents.
- Preview Agent renders only Scene 2.
- Scenes 1, 3, 4, etc. are not touched, re-generated, or re-rendered.
- This is enforced by scoping all commands to `target_id` within the affected scene only.
