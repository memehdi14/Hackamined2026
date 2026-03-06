# AGENT_ROLES.md
# Agent Roles and Responsibilities — StoryHack Agentic Video Editing System

---

## AGENT OVERVIEW

The system uses 9 specialized agents. Each agent has exactly one responsibility domain.
No agent performs tasks outside its defined scope.
All agents communicate via structured JSON. No agent passes natural language to another agent.

---

## 1. INTENT AGENT

**File:** `backend/agents/intent_agent.py`
**Triggered by:** Every raw user request before any other agent.
**Model:** OpenAI GPT-4o

### Responsibility
- Parse natural language user instructions into a structured Intent Object.
- Identify what the user wants to do (action), what they want to change (target), and when (time range).
- Classify ambiguous requests and generate clarification questions if needed.
- Always run first. No other agent runs until Intent Agent completes.

### Input
```json
{
  "user_message": "Remove the text at 16 seconds",
  "timeline_summary": { /* condensed timeline context */ }
}
```

### Output — Intent Object
```json
{
  "intent_id": "string (uuid)",
  "action": "string (enum: 'delete' | 'replace' | 'add' | 'trim' | 'style' | 'reorder' | 'set_tone' | 'set_depth' | 'add_effect' | 'add_filter' | 'replace_audio' | 'update_narration')",
  "target_type": "string (enum: 'text' | 'image' | 'audio' | 'clip' | 'scene' | 'effect' | 'transition')",
  "time_reference": {
    "start": "float or null",
    "end": "float or null"
  },
  "target_hint": "string (e.g. 'text overlay near 16 seconds')",
  "additional_params": { /* action-specific fields */ },
  "is_ambiguous": "boolean",
  "clarification_question": "string or null",
  "confidence": "float (0.0–1.0)",
  "source_reference": "user_instruction"
}
```

### Rules
- If `is_ambiguous` is true, stop pipeline and return clarification question to user.
- Never guess ambiguous intents. Always ask.
- Must complete within 3 seconds.

---

## 2. COMMAND PLANNER AGENT

**File:** `backend/agents/command_planner_agent.py`
**Triggered by:** Intent Agent output.
**Model:** OpenAI GPT-4o

### Responsibility
- Convert the Intent Object into one or more structured Edit Commands (see EDIT_COMMANDS.md).
- Select the correct `target_id` by looking up matching elements in the timeline.
- Validate that all referenced timeline IDs exist in `timeline.json`.
- Produce a command batch if the intent requires multiple operations.

### Input
```json
{
  "intent": { /* Intent Object */ },
  "timeline": { /* Full timeline.json */ }
}
```

### Output
```json
{
  "command_batch": {
    "batch_id": "string",
    "commands": [ /* EditCommand[] */ ],
    "description": "Delete text overlay at 16 seconds",
    "requires_approval": true
  },
  "confidence": 0.95,
  "source_reference": "user_instruction"
}
```

### Rules
- Never generate a command for a `target_id` that does not exist in the timeline.
- If no matching element is found, return an error with message `"No matching element found at [time]"`.
- Must include `source_reference` and `confidence` in output.

---

## 3. TIMELINE AGENT

**File:** `backend/agents/timeline_agent.py`
**Triggered by:** User approval of a Command Batch.
**No LLM call — deterministic logic only.**

### Responsibility
- Apply approved Edit Commands to `timeline.json` in order.
- Validate each command before applying it.
- Save timeline state to disk after every mutation.
- Increment `timeline.version` on every successful mutation.
- Write a new entry to `timeline.timeline_history` on every mutation.
- Recalculate `total_duration` and scene `start_time`/`end_time` after every structural change (add/delete/reorder scene).

### Input
```json
{
  "approved_command_batch": { /* CommandBatch */ },
  "current_timeline_path": "/projects/proj-001/timeline.json"
}
```

### Output
```json
{
  "success": true,
  "new_version": 4,
  "affected_scene_ids": ["scene-001"],
  "preview_invalidated": true
}
```

### Rules
- Do NOT call any LLM or external API.
- Validate every command before applying. Reject invalid commands with specific error codes.
- Never mutate the timeline without user approval signal.
- After every mutation, emit a `timeline_updated` event for the Preview Agent to consume.

---

## 4. TEXT AGENT

**File:** `backend/agents/text_agent.py`
**Triggered by:** Command Planner when `target_type == 'text'` or when narration regeneration is needed.
**Model:** OpenAI GPT-4o

### Responsibility
- Generate new text content for text overlays based on scene narration and source document.
- Suggest text edits when user requests rephrasing or tone adjustment.
- Format text overlay parameters (position, style, animation) intelligently.
- Support subtitle-style text generation from narration scripts.

### Input
```json
{
  "action": "generate | rephrase | adjust_tone",
  "current_content": "string or null",
  "scene_context": { /* scene object */ },
  "tone": "string",
  "source_reference": "string"
}
```

### Output
```json
{
  "suggested_content": "New text content here",
  "style_suggestions": { /* TextStyle */ },
  "confidence": 0.88,
  "source_reference": "Section 1 — Abstract"
}
```

### Rules
- All generated text must include `source_reference` traceable to the uploaded document.
- Never fabricate content not present in the source document.

---

## 5. IMAGE AGENT

**File:** `backend/agents/image_agent.py`
**Triggered by:** Command Planner when `target_type == 'image'`.
**Model:** OpenAI GPT-4o (for description), optional DALL-E for generation.

### Responsibility
- Suggest or select replacement images for image overlays.
- Describe what visual should appear at a given scene time.
- Validate uploaded image files (format, dimensions).
- Suggest size, position, and opacity parameters for image overlays.

### Input
```json
{
  "action": "suggest | validate | replace",
  "scene_context": { /* scene object */ },
  "new_file_path": "string or null"
}
```

### Output
```json
{
  "suggested_file_path": "/uploads/new_image.png",
  "position": { "x": 0.5, "y": 0.5 },
  "size": { "width": 0.7, "height": 0.6 },
  "opacity": 1.0,
  "confidence": 0.82,
  "source_reference": "Section 2 — Figure 1"
}
```

### Rules
- Only reference image files that exist in `/uploads/`.
- Validate image dimensions before suggesting size parameters.

---

## 6. AUDIO AGENT

**File:** `backend/agents/audio_agent.py`
**Triggered by:** Command Planner when `target_type == 'audio'`.
**Model:** OpenAI GPT-4o (for description); no direct audio generation in MVP.

### Responsibility
- Suggest volume, fade, and placement parameters for audio tracks.
- Validate uploaded audio files (format, duration).
- Detect silence in clips using FFmpeg (read-only, no edit).
- Generate trim_silence command parameters based on audio analysis.
- Suggest background music replacement when user requests it.

### Input
```json
{
  "action": "validate | analyze_silence | suggest_params",
  "audio_file_path": "string",
  "scene_context": { /* scene object */ }
}
```

### Output
```json
{
  "volume": 0.3,
  "fade_in": 1.5,
  "fade_out": 2.0,
  "silence_regions": [
    { "start": 2.0, "end": 4.0 }
  ],
  "confidence": 0.91,
  "source_reference": "audio_analysis"
}
```

### Rules
- Audio analysis (silence detection) uses FFmpeg in read-only mode.
- Do not modify the source audio file.

---

## 7. EFFECTS AGENT

**File:** `backend/agents/effects_agent.py`
**Triggered by:** Command Planner when `target_type == 'effect'` or `'transition'`.
**Model:** OpenAI GPT-4o

### Responsibility
- Suggest appropriate effects and filters for a scene based on its content and visual type.
- Generate Effect and Transition command parameters.
- Validate that effect time ranges fall within the target scene's duration.

### Input
```json
{
  "action": "suggest | validate",
  "effect_type": "zoom | blur | grayscale | ...",
  "scene_context": { /* scene object */ },
  "user_params": { /* optional user-specified parameters */ }
}
```

### Output
```json
{
  "effect_parameters": {
    "effect_type": "zoom",
    "start_time": 5.0,
    "end_time": 8.0,
    "direction": "in",
    "from_value": 1.0,
    "to_value": 1.4
  },
  "confidence": 0.85,
  "source_reference": "user_instruction"
}
```

### Rules
- Effect `start_time` and `end_time` must be within the parent scene's `start_time` and `end_time`.
- Reject out-of-bounds time ranges with error `"EFFECT_OUT_OF_SCENE_BOUNDS"`.

---

## 8. PREVIEW AGENT

**File:** `backend/agents/preview_agent.py`
**Triggered by:** Timeline Agent `timeline_updated` event OR explicit user preview request.
**No LLM call — uses MoviePy + FFmpeg.**

### Responsibility
- Generate a low-resolution preview video (720p, 15fps) from the current `timeline.json`.
- Preview covers only the affected scene(s) if `affected_scene_ids` is provided.
- Full timeline preview is generated only on explicit user request.
- Save preview to `/previews/preview_{version}.mp4`.
- Return the preview file path and duration to the frontend.

### Input
```json
{
  "timeline_path": "/projects/proj-001/timeline.json",
  "affected_scene_ids": ["scene-001"],
  "full_preview": false
}
```

### Output
```json
{
  "task_id": "string (uuid)",
  "status": "queued | processing | complete | error",
  "preview_url": "/previews/preview_4.mp4",
  "duration": 12.0,
  "rendered_at": "ISO8601 datetime"
}
```

### Rules
- Preview resolution: 1280x720, 15fps.
- Maximum preview generation time: 30 seconds for a single scene.
- Preview is always watermarked with "PREVIEW" text overlay.
- Never use the final render resolution for preview.

---

## 9. RENDER AGENT

**File:** `backend/agents/render_agent.py`
**Triggered by:** Explicit user "Export Video" action only.
**No LLM call — uses MoviePy + FFmpeg.**

### Responsibility
- Generate the final full-resolution export video from `timeline.json`.
- Render at full resolution and FPS specified in the timeline root.
- Apply all clips, text overlays, image overlays, audio tracks, effects, filters, and transitions.
- Save to `/exports/final_{timeline_id}_{version}.mp4`.
- Support export formats: MP4 (H.264), WebM (VP9).

### Input
```json
{
  "timeline_path": "/projects/proj-001/timeline.json",
  "export_format": "mp4",
  "output_path": "/exports/"
}
```

### Output
```json
{
  "task_id": "string (uuid)",
  "status": "queued | processing | complete | error",
  "export_url": "/exports/final_a1b2c3_v4.mp4",
  "file_size_bytes": 45234567,
  "duration": 59.0,
  "rendered_at": "ISO8601 datetime"
}
```

### Rules
- Full render is always async. Return `task_id` immediately.
- Progress updates via `/api/render/status/{task_id}` endpoint.
- No watermark on final export.
- Never export if timeline has any scene in `"error"` status.
