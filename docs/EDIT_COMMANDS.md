# EDIT_COMMANDS.md
# Edit Command Definitions — StoryHack Agentic Video Editing System

---

## 1. COMMAND SYSTEM RULES

- All edit commands are structured JSON objects.
- No agent produces raw FFmpeg strings.
- Commands are interpreted by the Timeline Agent to mutate `timeline.json`.
- Every command includes: `command_type`, `target_id`, `parameters`, `source_reference`, `confidence`.
- Commands are validated before execution. Invalid commands are rejected with error details.
- Commands are reversible. Every command application saves the previous state to `timeline_history`.

---

## 2. COMMAND ENVELOPE SCHEMA

Every command object follows this envelope:

```json
{
  "command_id": "string (uuid, assigned at generation)",
  "command_type": "string (see list below)",
  "target_id": "string (scene_id, text_id, clip_id, audio_id, image_id, or effect_id)",
  "target_type": "string (enum: 'scene' | 'clip' | 'text' | 'image' | 'audio' | 'effect')",
  "parameters": { /* command-specific parameters */ },
  "source_reference": "string (where the edit originates from)",
  "confidence": "float (0.0–1.0)",
  "generated_by": "string (agent name that produced this command)",
  "requires_approval": true
}
```

---

## 3. CLIP COMMANDS

### 3.1 trim
Trims a clip by adjusting its source start/end points.

```json
{
  "command_type": "trim",
  "target_id": "clip-001",
  "target_type": "clip",
  "parameters": {
    "new_source_start": 2.0,
    "new_source_end": 10.0
  }
}
```

### 3.2 trim_silence
Removes silent gaps in a clip between two time positions.

```json
{
  "command_type": "trim_silence",
  "target_id": "clip-001",
  "target_type": "clip",
  "parameters": {
    "silence_start": 2.0,
    "silence_end": 4.0
  }
}
```

### 3.3 set_clip_volume
Changes the volume of a specific clip.

```json
{
  "command_type": "set_clip_volume",
  "target_id": "clip-001",
  "target_type": "clip",
  "parameters": {
    "volume": 0.5
  }
}
```

### 3.4 mute_clip
Mutes a clip entirely.

```json
{
  "command_type": "mute_clip",
  "target_id": "clip-001",
  "target_type": "clip",
  "parameters": {}
}
```

---

## 4. TEXT COMMANDS

### 4.1 add_text
Adds a new text overlay to a scene.

```json
{
  "command_type": "add_text",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "content": "AI-Powered Video Editing",
    "start_time": 1.0,
    "end_time": 10.0,
    "position": { "x": 0.5, "y": 0.85 },
    "style": {
      "font_size": 48,
      "font_family": "Inter",
      "color": "#FFFFFF",
      "background_color": "transparent",
      "bold": true,
      "italic": false,
      "alignment": "center"
    },
    "animation": "fade_in"
  }
}
```

### 4.2 replace_text
Replaces the content of an existing text overlay at a given time.

```json
{
  "command_type": "replace_text",
  "target_id": "text-001",
  "target_type": "text",
  "parameters": {
    "new_content": "Updated Title Text"
  }
}
```

### 4.3 delete_text
Deletes a text overlay element from the timeline.

```json
{
  "command_type": "delete_text",
  "target_id": "text-001",
  "target_type": "text",
  "parameters": {}
}
```

### 4.4 move_text
Changes the time range of an existing text overlay.

```json
{
  "command_type": "move_text",
  "target_id": "text-001",
  "target_type": "text",
  "parameters": {
    "new_start_time": 5.0,
    "new_end_time": 12.0
  }
}
```

### 4.5 style_text
Updates the visual style of a text overlay.

```json
{
  "command_type": "style_text",
  "target_id": "text-001",
  "target_type": "text",
  "parameters": {
    "style": {
      "font_size": 36,
      "color": "#FFD700",
      "bold": false
    }
  }
}
```

---

## 5. IMAGE COMMANDS

### 5.1 replace_image
Replaces the source file of an existing image overlay.

```json
{
  "command_type": "replace_image",
  "target_id": "img-001",
  "target_type": "image",
  "parameters": {
    "new_file_path": "/uploads/new_diagram.png"
  }
}
```

### 5.2 add_image
Adds a new image overlay to a scene.

```json
{
  "command_type": "add_image",
  "target_id": "scene-002",
  "target_type": "scene",
  "parameters": {
    "file_path": "/uploads/chart.png",
    "start_time": 15.0,
    "end_time": 25.0,
    "position": { "x": 0.5, "y": 0.5 },
    "size": { "width": 0.6, "height": 0.5 },
    "opacity": 1.0
  }
}
```

### 5.3 delete_image
Removes an image overlay from the timeline.

```json
{
  "command_type": "delete_image",
  "target_id": "img-001",
  "target_type": "image",
  "parameters": {}
}
```

### 5.4 resize_image
Changes the size or position of an image overlay.

```json
{
  "command_type": "resize_image",
  "target_id": "img-001",
  "target_type": "image",
  "parameters": {
    "size": { "width": 0.4, "height": 0.35 },
    "position": { "x": 0.75, "y": 0.25 }
  }
}
```

---

## 6. AUDIO COMMANDS

### 6.1 replace_audio
Replaces the background music or voiceover file.

```json
{
  "command_type": "replace_audio",
  "target_id": "audio-001",
  "target_type": "audio",
  "parameters": {
    "new_file_path": "/uploads/new_background_music.mp3"
  }
}
```

### 6.2 add_audio
Adds a new audio track.

```json
{
  "command_type": "add_audio",
  "target_id": "timeline-root",
  "target_type": "scene",
  "parameters": {
    "file_path": "/uploads/narration.mp3",
    "start_time": 0.0,
    "end_time": 59.0,
    "volume": 0.9,
    "fade_in": 1.0,
    "fade_out": 2.0,
    "audio_type": "voiceover"
  }
}
```

### 6.3 delete_audio
Removes an audio track.

```json
{
  "command_type": "delete_audio",
  "target_id": "audio-001",
  "target_type": "audio",
  "parameters": {}
}
```

### 6.4 set_audio_volume
Sets the volume of an audio track.

```json
{
  "command_type": "set_audio_volume",
  "target_id": "audio-001",
  "target_type": "audio",
  "parameters": {
    "volume": 0.3
  }
}
```

---

## 7. EFFECT COMMANDS

### 7.1 add_zoom
Adds a zoom-in or zoom-out effect to a scene.

```json
{
  "command_type": "add_zoom",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "start_time": 5.0,
    "end_time": 8.0,
    "direction": "in",
    "from_value": 1.0,
    "to_value": 1.4
  }
}
```

### 7.2 add_filter
Applies a visual filter to a scene or clip for a time range.

```json
{
  "command_type": "add_filter",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "filter_name": "grayscale",
    "start_time": 0.0,
    "end_time": 12.0,
    "intensity": 1.0
  }
}
```

Supported `filter_name` values: `"grayscale"` | `"blur"` | `"brightness"` | `"contrast"` | `"vignette"`

### 7.3 delete_effect
Removes an effect from the timeline.

```json
{
  "command_type": "delete_effect",
  "target_id": "effect-001",
  "target_type": "effect",
  "parameters": {}
}
```

### 7.4 add_transition
Adds a transition between scenes.

```json
{
  "command_type": "add_transition",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "position": "out",
    "transition_type": "dissolve",
    "duration": 0.8
  }
}
```

---

## 8. SCENE COMMANDS

### 8.1 add_scene
Inserts a new scene at a given index.

```json
{
  "command_type": "add_scene",
  "target_id": "timeline-root",
  "target_type": "scene",
  "parameters": {
    "insert_at_index": 2,
    "label": "New Scene",
    "duration": 10.0,
    "narration_script": "This is a new scene.",
    "visual_type": "text",
    "source_reference": "user_instruction"
  }
}
```

### 8.2 delete_scene
Deletes a scene from the timeline.

```json
{
  "command_type": "delete_scene",
  "target_id": "scene-003",
  "target_type": "scene",
  "parameters": {}
}
```

### 8.3 reorder_scene
Moves a scene to a different position in the timeline.

```json
{
  "command_type": "reorder_scene",
  "target_id": "scene-003",
  "target_type": "scene",
  "parameters": {
    "new_index": 1
  }
}
```

### 8.4 update_narration
Updates the narration script of a scene.

```json
{
  "command_type": "update_narration",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "new_narration_script": "Updated narration text for this scene."
  }
}
```

### 8.5 set_scene_tone
Changes the tone of a scene (affects regeneration hints).

```json
{
  "command_type": "set_scene_tone",
  "target_id": "scene-001",
  "target_type": "scene",
  "parameters": {
    "tone": "formal"
  }
}
```

---

## 9. COMMAND BATCH FORMAT

Multiple commands can be batched as an array. All commands in a batch require a single user approval.

```json
{
  "batch_id": "string (uuid)",
  "commands": [
    { /* command 1 */ },
    { /* command 2 */ }
  ],
  "description": "Human-readable summary of what this batch does",
  "requires_approval": true
}
```

---

## 10. COMMAND RESPONSE FORMAT

After a command is executed, the Timeline Agent returns:

```json
{
  "success": true,
  "command_id": "string",
  "new_timeline_version": 4,
  "affected_scenes": ["scene-001"],
  "preview_invalidated": true,
  "error": null
}
```

On failure:

```json
{
  "success": false,
  "command_id": "string",
  "new_timeline_version": null,
  "affected_scenes": [],
  "preview_invalidated": false,
  "error": {
    "code": "INVALID_TARGET_ID",
    "message": "text-999 does not exist in timeline"
  }
}
```
