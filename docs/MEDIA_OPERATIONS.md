# MEDIA_OPERATIONS.md
# Media Operations Reference — StoryHack Agentic Video Editing System

---

## 1. TEXT OVERLAY OPERATIONS

### 1.1 Supported Text Types
- Scene title (large, centered, near bottom)
- Subtitle / caption (small, bottom strip)
- Key point callout (medium, positioned mid-frame)
- Citation / source label (small, bottom-right corner)

### 1.2 Text Rendering Behavior
- Text is rendered as an overlay on top of the video frame using MoviePy `TextClip`.
- Font is loaded from `/assets/fonts/` directory.
- Default font: `Inter-Bold.ttf` for titles, `Inter-Regular.ttf` for subtitles.
- Text position uses normalized coordinates (0.0–1.0 of frame size).
- Text is rendered at the timeline's native resolution (e.g. 1920x1080).

### 1.3 Text Animation Behavior
| Animation | Implementation |
|---|---|
| `none` | Clip starts and ends with full opacity |
| `fade_in` | Opacity 0→1 over first 0.5s |
| `slide_in` | Position shifts from y+50px to target y over 0.5s |
| `typewriter` | Characters revealed one by one at 30 chars/sec |

### 1.4 Text Timing Rules
- `start_time` and `end_time` must be within the parent scene's time range.
- Minimum text duration: 0.5 seconds.
- Text overlays with the same time range may coexist but must not share the same position.

### 1.5 Text Add / Replace / Delete Rules
- `add_text`: Creates new `TextOverlay` object in scene's `text_overlays[]`.
- `replace_text`: Updates `content` field only. All other fields unchanged unless explicitly specified.
- `delete_text`: Removes the object from `text_overlays[]`. Does not affect other elements.
- `style_text`: Merges new style fields. Fields not specified remain unchanged.

---

## 2. IMAGE OVERLAY OPERATIONS

### 2.1 Supported Image Formats
- PNG (preferred, supports transparency)
- JPEG
- WebP

### 2.2 Image Rendering Behavior
- Rendered using MoviePy `ImageClip` overlaid on the video frame.
- Position and size are normalized (0.0–1.0 of frame dimensions).
- Opacity is applied as alpha channel (0.0 = invisible, 1.0 = fully visible).
- Images are auto-resized to the specified `size` parameters using bilinear resampling.

### 2.3 Image Timing Rules
- `start_time` and `end_time` must be within the parent scene's time range.
- Minimum image display duration: 0.5 seconds.

### 2.4 Image Add / Replace / Delete Rules
- `add_image`: Creates new `ImageOverlay` in scene's `image_overlays[]`.
- `replace_image`: Updates `file_path` only. All other fields remain unless specified.
- `delete_image`: Removes the object from `image_overlays[]`.
- `resize_image`: Updates `size` and/or `position` fields only.

### 2.5 Image Validation
- File must exist at specified absolute path before command is accepted.
- If file not found: return error `"IMAGE_FILE_NOT_FOUND"` with the path.
- Recommended minimum resolution: 640x480px. Warn if smaller.

---

## 3. AUDIO OPERATIONS

### 3.1 Supported Audio Formats
- MP3 (preferred for background music)
- WAV (preferred for voiceover)
- AAC

### 3.2 Audio Track Types and Behavior

| Type | Scope | Typical Volume | Notes |
|---|---|---|---|
| `background_music` | Global or scene | 0.15–0.25 | Loops if `loop: true` |
| `voiceover` | Scene or global | 0.8–1.0 | Never loops |
| `sound_effect` | Scene-local | 0.5–0.8 | Short clips |

### 3.3 Audio Rendering Behavior
- Mixed using MoviePy `CompositeAudioClip`.
- All tracks at the same time are mixed additively (summed with clipping at 1.0).
- Fade in/out applied as linear volume ramp.
- `loop: true` clips the looping audio to match total scene duration.

### 3.4 Background Music Rules
- Only one background music track at a time (globally).
- New `replace_audio` command on `background_music` type replaces existing track.
- Background music volume must never exceed 0.3 to avoid drowning voiceover.

### 3.5 Voiceover Rules
- Each scene should have at most one voiceover track.
- Voiceover duration must not exceed scene duration.
- If voiceover is shorter than scene, audio ends early (no looping).

### 3.6 Silence Detection (Audio Agent)
- Uses FFmpeg `silencedetect` filter in read-only mode.
- Silence threshold: `-30dB`, minimum duration: `0.5s`.
- Returns list of `{ start: float, end: float }` silence regions.
- These regions are passed as parameters to `trim_silence` command.

### 3.7 Audio Add / Replace / Delete Rules
- `add_audio`: Creates new `AudioTrack` in `scene.clips[]` (scene-local) or `timeline.global_audio[]` (global).
- `replace_audio`: Replaces `file_path` of existing track. All other fields unchanged unless specified.
- `delete_audio`: Removes track from its array.
- `set_audio_volume`: Updates `volume` field only.

---

## 4. VIDEO EFFECTS OPERATIONS

### 4.1 Zoom Effect
- Implemented as scale transform on video frames using MoviePy `resize()`.
- `from_value`: starting scale multiplier (1.0 = no zoom).
- `to_value`: ending scale multiplier.
- Scale is linearly interpolated frame-by-frame between start and end time.
- Center of zoom is always the center of the frame.

**Example:** Zoom in from 1.0 to 1.3 over 3 seconds:
```
Each frame at time t (within start..end):
  scale = from_value + (to_value - from_value) * (t - start) / (end - start)
  frame = resize(frame, scale)
  frame = center_crop(frame, original_size)
```

### 4.2 Pan Effect
- Implemented as translation of the source frame.
- `direction`: `"left"` | `"right"` | `"up"` | `"down"`
- `intensity`: fraction of frame width/height to pan (0.0–0.3 recommended).

### 4.3 Filter Operations

| Filter | MoviePy / FFmpeg Implementation | Parameters |
|---|---|---|
| `grayscale` | `vfx.blackwhite` | `intensity` (0.0–1.0, 1.0 = full grayscale) |
| `blur` | `vfx.blur` | `intensity` (radius in pixels, 1–20) |
| `brightness` | `vfx.colorx` | `intensity` (multiplier, 0.5–2.0) |
| `contrast` | Custom frame processing | `intensity` (multiplier, 0.5–2.0) |
| `vignette` | FFmpeg `vignette` filter | `intensity` (0.0–1.0) |

### 4.4 Effect Timing Rules
- Effect `start_time` and `end_time` must be within parent scene boundaries.
- Multiple effects on the same scene are applied in order of their `start_time`.
- Overlapping effects on the same time range are applied sequentially (not merged).

### 4.5 Effect Add / Delete Rules
- `add_zoom`, `add_filter`: Create new `Effect` object in `scene.effects[]`.
- `delete_effect`: Remove effect by `effect_id` from `scene.effects[]`.
- No `replace_effect` command. To update: delete then add.

---

## 5. TRANSITION OPERATIONS

### 5.1 Supported Transitions

| Type | Description | Rendered Via |
|---|---|---|
| `cut` | Immediate cut, no blend | Default (no processing needed) |
| `fade` | Fade to black and back | MoviePy `vfx.fadeout` + `fadein` |
| `dissolve` | Cross-fade between scenes | MoviePy `CompositeVideoClip` with opacity ramp |
| `wipe_left` | Scene B slides in from right | Custom frame blending |
| `wipe_right` | Scene B slides in from left | Custom frame blending |

### 5.2 Transition Duration Rules
- Minimum: 0.1 seconds.
- Maximum: 2.0 seconds.
- Transition duration is shared between the outgoing and incoming scene.
- The timeline `total_duration` is NOT extended by transitions. Transitions overlap scene end/start frames.

### 5.3 Transition Position
- `"in"` transition: applied at the start of the scene (coming from previous scene).
- `"out"` transition: applied at the end of the scene (going to next scene).
- For the first scene: `"in"` transition is ignored.
- For the last scene: `"out"` transition is ignored.

---

## 6. INFOGRAPHIC / IMAGE EDITING OPERATIONS (Bonus)

Support for editing static infographic images (PNG/JPG) as a bonus feature.

### 6.1 Supported Operations on Infographics
- Replace text region in image (using OpenCV + PIL)
- Replace image region
- Add annotation overlay
- Adjust brightness/contrast

### 6.2 Infographic Editing Pipeline
```
User Instruction
    ↓
Intent Agent (target_type: 'infographic_region')
    ↓
Command Planner (generates image editing commands)
    ↓
Image Agent (identifies region using bounding box detection)
    ↓
Preview Agent (generates preview of edited image)
    ↓
User Approves
    ↓
Final edited PNG exported
```

### 6.3 Infographic Commands
- `replace_text_region(bounding_box, new_text)`: Replaces text within detected region.
- `replace_image_region(bounding_box, new_image_path)`: Replaces image in a region.
- `add_annotation(position, text, style)`: Adds text annotation.
