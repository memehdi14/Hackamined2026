# RENDERING_LOGIC.md
# Preview and Final Rendering Rules — StoryHack Agentic Video Editing System

---

## 1. RENDERING ARCHITECTURE

All rendering reads from `timeline.json`. The renderer NEVER reads from the raw source video directly without going through the timeline definition.

```
timeline.json
     ↓
Rendering Engine (MoviePy + FFmpeg)
     ↓ (reads clips, overlays, audio, effects, transitions)
Compositor
     ↓
Output Video File
```

Two rendering modes:
1. **Preview Render** — low resolution, fast, scene-scoped
2. **Final Render** — full resolution, full timeline, for export

---

## 2. PREVIEW RENDERING

### 2.1 Trigger Conditions
- Triggered automatically by Preview Agent after every successful Timeline Agent mutation.
- Can be triggered manually by user clicking [▶] on a scene card.
- Full timeline preview triggered manually by user only.

### 2.2 Preview Render Parameters
| Parameter | Value |
|---|---|
| Resolution | 1280 × 720 (720p) |
| FPS | 15 |
| Video Codec | H.264 (libx264) |
| Audio Codec | AAC |
| Bitrate | 1500 kbps |
| Watermark | "PREVIEW" text overlay, bottom-right, 30% opacity |
| Scope | Affected scenes only (unless full preview requested) |

### 2.3 Preview Output Path
```
/previews/{project_id}/preview_v{version}_{scene_id}.mp4    ← single scene
/previews/{project_id}/preview_v{version}_full.mp4          ← full preview
```

### 2.4 Preview Render Process (Step by Step)

```python
# Step 1: Load timeline
timeline = load_json(timeline_path)

# Step 2: Filter to affected scenes only
scenes = [s for s in timeline["scenes"] if s["scene_id"] in affected_scene_ids]

# Step 3: For each scene, build VideoClip
for scene in scenes:
    base_clip = build_base_clip(scene)        # loads source video clip or generates background
    base_clip = apply_effects(base_clip, scene["effects"])
    base_clip = apply_text_overlays(base_clip, scene["text_overlays"])
    base_clip = apply_image_overlays(base_clip, scene["image_overlays"])
    base_clip = apply_audio(base_clip, scene)
    scene_clips.append(base_clip)

# Step 4: Concatenate scenes with transitions
final_clip = concatenate_with_transitions(scene_clips, timeline["scenes"])

# Step 5: Apply global audio
final_clip = apply_global_audio(final_clip, timeline["global_audio"])

# Step 6: Add watermark
final_clip = add_watermark(final_clip, "PREVIEW")

# Step 7: Write to file
final_clip.write_videofile(output_path, fps=15, resolution=(1280, 720))
```

### 2.5 Preview Invalidation Rule
- A preview is **invalidated** when any of the following change:
  - Any element in the affected scene's `text_overlays`, `image_overlays`, `clips`, `effects`
  - The scene's `transitions`
  - The scene's `narration_script`
  - Any `global_audio` track
- Invalidated previews must be deleted from disk and regenerated.
- Frontend must show "Preview outdated — regenerating..." until new preview is ready.

### 2.6 Preview Status Polling
Frontend polls `/api/preview/status/{task_id}` every 2 seconds.

Response:
```json
{
  "task_id": "string",
  "status": "queued | processing | complete | error",
  "progress_percent": 45,
  "preview_url": "/previews/proj-001/preview_v4_scene-001.mp4",
  "error_message": null
}
```

---

## 3. FINAL RENDERING

### 3.1 Trigger Condition
- Only triggered by user clicking "Export Video" in top bar.
- Never triggered automatically.

### 3.2 Final Render Parameters
| Parameter | Value |
|---|---|
| Resolution | From `timeline.resolution` (default 1920×1080) |
| FPS | From `timeline.fps` (default 30) |
| Video Codec | H.264 (libx264) for MP4; VP9 for WebM |
| Audio Codec | AAC for MP4; Opus for WebM |
| Bitrate | 8000 kbps |
| Watermark | None |
| Scope | Full timeline (all scenes) |

### 3.3 Final Render Output Path
```
/exports/{project_id}/final_{timeline_id}_v{version}.mp4
```

### 3.4 Pre-Render Validation
Before starting final render, validate:
- [ ] No scene has `status == "error"`
- [ ] All referenced clip source files exist on disk
- [ ] All referenced image files exist on disk
- [ ] All referenced audio files exist on disk
- [ ] Total duration > 0
- [ ] Timeline version is consistent with last saved state

If any validation fails: return error list to user. Do NOT start render.

### 3.5 Final Render Process (Step by Step)

```python
# Step 1: Load and validate timeline
timeline = load_and_validate_json(timeline_path)

# Step 2: Build all scene clips in order
scene_clips = []
for scene in sorted(timeline["scenes"], key=lambda s: s["scene_index"]):
    base_clip = build_base_clip(scene)
    base_clip = apply_effects(base_clip, scene["effects"])
    base_clip = apply_text_overlays(base_clip, scene["text_overlays"])
    base_clip = apply_image_overlays(base_clip, scene["image_overlays"])
    base_clip = apply_scene_audio(base_clip, scene)
    scene_clips.append((scene, base_clip))

# Step 3: Concatenate with transitions at full resolution
final_clip = concatenate_with_transitions_full(scene_clips, timeline["scenes"])

# Step 4: Apply global audio tracks
final_clip = apply_global_audio(final_clip, timeline["global_audio"])

# Step 5: Write output
final_clip.write_videofile(
    output_path,
    fps=timeline["fps"],
    codec="libx264",
    audio_codec="aac",
    bitrate="8000k"
)
```

### 3.6 Final Render Progress Reporting
Render Agent emits progress events as percentage (0–100).
Calculated as: `scenes_completed / total_scenes * 100`
Frontend polls `/api/render/status/{task_id}` every 2 seconds.

Response:
```json
{
  "task_id": "string",
  "status": "queued | processing | complete | error",
  "progress_percent": 60,
  "export_url": null,
  "file_size_bytes": null,
  "error_message": null
}
```

On completion:
```json
{
  "task_id": "string",
  "status": "complete",
  "progress_percent": 100,
  "export_url": "/exports/proj-001/final_a1b2c3_v4.mp4",
  "file_size_bytes": 45234567,
  "error_message": null
}
```

---

## 4. BASE CLIP CONSTRUCTION

### 4.1 When scene has `clips[]`:
- Load source video from `clip.source_file`.
- Subclip from `clip.source_start` to `clip.source_end`.
- Set volume using `clip.volume`.

### 4.2 When scene has no clips (visual-only scene):
- Generate a solid color background (default: black `#000000`).
- Duration equals `scene.duration`.
- Resolution equals `timeline.resolution`.

### 4.3 Visual Type Handling

| `visual_type` | Base Clip Construction |
|---|---|
| `text` | Black background clip of `scene.duration` |
| `image` | Black background clip; image overlaid |
| `chart` | Black background clip; chart image overlaid |
| `animation` | Black background clip; animated sequence overlaid |
| `video_clip` | Source video clip loaded from `clips[0]` |

---

## 5. EFFECT APPLICATION ORDER

Effects are applied in this order per scene. Changing this order changes the output.

1. Base clip constructed
2. Trim applied (clip duration set)
3. Zoom/Pan effects applied (spatial transforms)
4. Blur/Brightness/Contrast/Grayscale filters applied
5. Vignette applied (always last spatial filter)
6. Image overlays composited
7. Text overlays composited
8. Scene-local audio mixed in
9. Transitions applied (during concatenation step)
10. Global audio mixed in (after all scenes are concatenated)
11. Watermark applied (preview only, last step)

---

## 6. TRANSITION RENDERING IMPLEMENTATION

### fade
```python
outgoing = outgoing_clip.fadeout(transition.duration)
incoming = incoming_clip.fadein(transition.duration)
result = concatenate_videoclips([outgoing, incoming])
```

### dissolve
```python
# Overlapping clips with linearly interpolated opacity
crossfade_duration = transition.duration
result = CompositeVideoClip([
    outgoing_clip,
    incoming_clip.set_start(outgoing_clip.duration - crossfade_duration)
                 .crossfadein(crossfade_duration)
])
```

### cut
```python
result = concatenate_videoclips([outgoing_clip, incoming_clip])
```

---

## 7. AUDIO MIXING RULES

- All audio tracks at the same time position are mixed additively.
- Final mix is clamped to range [-1.0, 1.0] to prevent clipping.
- Voiceover always has priority: if voiceover + background music sum exceeds 1.0, background music is auto-ducked to 0.15.
- Auto-ducking is applied automatically by the renderer. No command needed.

---

## 8. ERROR HANDLING IN RENDERING

| Error | Action |
|---|---|
| Source clip file not found | Abort render. Return `"CLIP_FILE_NOT_FOUND"` with path. |
| Image file not found | Abort render. Return `"IMAGE_FILE_NOT_FOUND"` with path. |
| Audio file not found | Abort render. Return `"AUDIO_FILE_NOT_FOUND"` with path. |
| Invalid time range in element | Skip element. Log warning. Continue render. |
| MoviePy exception | Abort render. Return `"RENDER_ENGINE_ERROR"` with exception message. |
| Disk full | Abort render. Return `"DISK_FULL"` error. |
