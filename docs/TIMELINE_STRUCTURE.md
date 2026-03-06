# TIMELINE_STRUCTURE.md
# Timeline JSON Schema — StoryHack Agentic Video Editing System

---

## 1. OVERVIEW

The Timeline JSON is the central editable state of the system.
It describes every element of the video: clips, text overlays, images, audio, effects, filters, and transitions.
The renderer reads this JSON to produce the output video.
This file is always stored at: `project_dir/timeline.json`

---

## 2. ROOT SCHEMA

```json
{
  "timeline_id": "string (uuid)",
  "project_name": "string",
  "source_document": "string (path to original uploaded document/video)",
  "created_at": "ISO8601 datetime string",
  "updated_at": "ISO8601 datetime string",
  "version": "integer (increments on every mutation)",
  "total_duration": "float (seconds)",
  "resolution": {
    "width": "integer (pixels)",
    "height": "integer (pixels)"
  },
  "fps": "integer (frames per second, default: 30)",
  "scenes": [ /* Scene[] */ ],
  "global_audio": [ /* AudioTrack[] */ ],
  "timeline_history": [ /* TimelineVersion[] */ ]
}
```

---

## 3. SCENE SCHEMA

Each scene is an independent, isolated unit of the video.

```json
{
  "scene_id": "string (uuid)",
  "scene_index": "integer (0-based order)",
  "label": "string (display name, e.g. 'Introduction to AI Video Editing')",
  "status": "string (enum: 'ready' | 'draft' | 'error')",
  "start_time": "float (seconds, absolute from video start)",
  "end_time": "float (seconds, absolute from video start)",
  "duration": "float (end_time - start_time)",
  "source_reference": "string (e.g. 'Section 1 of uploaded paper')",
  "clips": [ /* Clip[] */ ],
  "text_overlays": [ /* TextOverlay[] */ ],
  "image_overlays": [ /* ImageOverlay[] */ ],
  "effects": [ /* Effect[] */ ],
  "transitions": {
    "in": "TransitionObject | null",
    "out": "TransitionObject | null"
  },
  "narration_script": "string (full narration text for this scene)",
  "visual_type": "string (enum: 'text' | 'image' | 'chart' | 'animation' | 'video_clip')",
  "tone": "string (enum: 'technical' | 'conversational' | 'formal' | 'beginner')",
  "depth_level": "string (enum: 'expert' | 'intermediate' | 'beginner')",
  "confidence": "float (0.0–1.0, AI confidence in this scene's content)",
  "version_history": [ /* SceneVersion[] */ ]
}
```

---

## 4. CLIP SCHEMA

```json
{
  "clip_id": "string (uuid)",
  "source_file": "string (absolute path to video file)",
  "source_start": "float (seconds into source file to begin)",
  "source_end": "float (seconds into source file to end)",
  "timeline_start": "float (absolute seconds in timeline)",
  "timeline_end": "float (absolute seconds in timeline)",
  "volume": "float (0.0–1.0)",
  "playback_rate": "float (1.0 = normal)",
  "muted": "boolean"
}
```

---

## 5. TEXT OVERLAY SCHEMA

```json
{
  "text_id": "string (uuid)",
  "content": "string (text to display)",
  "start_time": "float (absolute seconds in timeline)",
  "end_time": "float (absolute seconds in timeline)",
  "position": {
    "x": "float (0.0–1.0, fraction of frame width)",
    "y": "float (0.0–1.0, fraction of frame height)"
  },
  "style": {
    "font_size": "integer (pixels)",
    "font_family": "string",
    "color": "string (hex, e.g. '#FFFFFF')",
    "background_color": "string (hex or 'transparent')",
    "bold": "boolean",
    "italic": "boolean",
    "alignment": "string (enum: 'left' | 'center' | 'right')"
  },
  "animation": "string (enum: 'none' | 'fade_in' | 'slide_in' | 'typewriter')",
  "source_reference": "string"
}
```

---

## 6. IMAGE OVERLAY SCHEMA

```json
{
  "image_id": "string (uuid)",
  "file_path": "string (absolute path to image file)",
  "start_time": "float",
  "end_time": "float",
  "position": {
    "x": "float (0.0–1.0)",
    "y": "float (0.0–1.0)"
  },
  "size": {
    "width": "float (0.0–1.0, fraction of frame width)",
    "height": "float (0.0–1.0, fraction of frame height)"
  },
  "opacity": "float (0.0–1.0)",
  "source_reference": "string"
}
```

---

## 7. AUDIO TRACK SCHEMA

Used for both scene-local audio and global background music.

```json
{
  "audio_id": "string (uuid)",
  "file_path": "string (absolute path to audio file)",
  "start_time": "float",
  "end_time": "float",
  "volume": "float (0.0–1.0)",
  "fade_in": "float (seconds, 0 = no fade)",
  "fade_out": "float (seconds, 0 = no fade)",
  "loop": "boolean",
  "audio_type": "string (enum: 'background_music' | 'voiceover' | 'sound_effect')"
}
```

---

## 8. EFFECT SCHEMA

```json
{
  "effect_id": "string (uuid)",
  "effect_type": "string (enum: 'zoom' | 'pan' | 'blur' | 'brightness' | 'contrast' | 'grayscale' | 'vignette')",
  "start_time": "float",
  "end_time": "float",
  "parameters": {
    "intensity": "float (effect-specific, 0.0–1.0)",
    "direction": "string (optional, e.g. 'in' | 'out' | 'left' | 'right')",
    "from_value": "float (optional, for animated effects)",
    "to_value": "float (optional, for animated effects)"
  }
}
```

---

## 9. TRANSITION SCHEMA

```json
{
  "transition_type": "string (enum: 'cut' | 'fade' | 'dissolve' | 'wipe_left' | 'wipe_right')",
  "duration": "float (seconds)"
}
```

---

## 10. TIMELINE VERSION SCHEMA

```json
{
  "version": "integer",
  "timestamp": "ISO8601 datetime string",
  "changed_by": "string (enum: 'user' | 'agent_name')",
  "commands_applied": [ /* EditCommand[] (see EDIT_COMMANDS.md) */ ],
  "snapshot": { /* Full timeline JSON at this version */ }
}
```

---

## 11. COMPLETE EXAMPLE TIMELINE JSON

```json
{
  "timeline_id": "a1b2c3d4-0000-0000-0000-000000000001",
  "project_name": "AI Video Editing Explainer",
  "source_document": "/uploads/research_paper.pdf",
  "created_at": "2026-03-06T10:00:00Z",
  "updated_at": "2026-03-06T10:45:00Z",
  "version": 3,
  "total_duration": 59.0,
  "resolution": { "width": 1920, "height": 1080 },
  "fps": 30,
  "scenes": [
    {
      "scene_id": "scene-001",
      "scene_index": 0,
      "label": "Introduction to AI Video Editing",
      "status": "ready",
      "start_time": 0.0,
      "end_time": 12.0,
      "duration": 12.0,
      "source_reference": "Section 1 — Abstract",
      "visual_type": "text",
      "tone": "conversational",
      "depth_level": "beginner",
      "confidence": 0.92,
      "narration_script": "The Agentic Video Editing System is an AI-powered platform that automatically converts written content into structured videos.",
      "clips": [
        {
          "clip_id": "clip-001",
          "source_file": "/uploads/source_video.mp4",
          "source_start": 0.0,
          "source_end": 12.0,
          "timeline_start": 0.0,
          "timeline_end": 12.0,
          "volume": 0.8,
          "playback_rate": 1.0,
          "muted": false
        }
      ],
      "text_overlays": [
        {
          "text_id": "text-001",
          "content": "Introduction to AI Video Editing",
          "start_time": 1.0,
          "end_time": 11.0,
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
          "animation": "fade_in",
          "source_reference": "user_instruction"
        }
      ],
      "image_overlays": [],
      "effects": [],
      "transitions": {
        "in": null,
        "out": { "transition_type": "fade", "duration": 0.5 }
      },
      "version_history": []
    },
    {
      "scene_id": "scene-002",
      "scene_index": 1,
      "label": "System Architecture Overview",
      "status": "ready",
      "start_time": 12.0,
      "end_time": 27.0,
      "duration": 15.0,
      "source_reference": "Section 2 — Architecture",
      "visual_type": "chart",
      "tone": "technical",
      "depth_level": "expert",
      "confidence": 0.87,
      "narration_script": "The system operates on a timeline representation rather than directly editing video files.",
      "clips": [],
      "text_overlays": [],
      "image_overlays": [
        {
          "image_id": "img-001",
          "file_path": "/uploads/architecture_diagram.png",
          "start_time": 12.0,
          "end_time": 27.0,
          "position": { "x": 0.5, "y": 0.5 },
          "size": { "width": 0.8, "height": 0.7 },
          "opacity": 1.0,
          "source_reference": "Section 2, Figure 1"
        }
      ],
      "effects": [
        {
          "effect_id": "effect-001",
          "effect_type": "zoom",
          "start_time": 14.0,
          "end_time": 17.0,
          "parameters": {
            "intensity": 0.3,
            "direction": "in",
            "from_value": 1.0,
            "to_value": 1.3
          }
        }
      ],
      "transitions": {
        "in": { "transition_type": "dissolve", "duration": 0.5 },
        "out": { "transition_type": "fade", "duration": 0.5 }
      },
      "version_history": []
    }
  ],
  "global_audio": [
    {
      "audio_id": "audio-001",
      "file_path": "/uploads/background_music.mp3",
      "start_time": 0.0,
      "end_time": 59.0,
      "volume": 0.2,
      "fade_in": 2.0,
      "fade_out": 3.0,
      "loop": true,
      "audio_type": "background_music"
    }
  ],
  "timeline_history": [
    {
      "version": 1,
      "timestamp": "2026-03-06T10:00:00Z",
      "changed_by": "user",
      "commands_applied": [],
      "snapshot": {}
    }
  ]
}
```

---

## 12. VALIDATION RULES

- `start_time` must always be less than `end_time` for any element.
- `scene_index` values must be unique and contiguous starting from 0.
- All `*_id` fields must be unique UUIDs across the entire timeline.
- `total_duration` must equal the `end_time` of the last scene.
- Scene `start_time` and `end_time` must not overlap with adjacent scenes.
- All file paths must be absolute paths that exist on the server filesystem.
- `confidence` must be a float between 0.0 and 1.0 inclusive.
