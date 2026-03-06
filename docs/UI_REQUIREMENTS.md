# UI_REQUIREMENTS.md
# UI Structure and Interaction Requirements — StoryHack Agentic Video Editing System

---

## 1. LAYOUT STRUCTURE

The UI has three main views:

### View 1 — Upload / Project Start Page
### View 2 — Main Editor Page (3-column layout)
### View 3 — Export / Download Page

---

## 2. VIEW 1 — UPLOAD PAGE

**Route:** `/`

### Elements
- Drag-and-drop upload zone accepting: `.pdf`, `.mp4`, `.mp3`, `.png`, `.jpg`.
- File type label: "Upload research paper, video, audio, or infographic"
- "Start Editing" button — disabled until a file is uploaded.
- File name + size displayed after upload.

### Behavior
- On file upload: send multipart POST to `/api/project/create`.
- On success: redirect to `/editor/{project_id}`.
- On failure: display error message inline below upload zone.

---

## 3. VIEW 2 — MAIN EDITOR PAGE

**Route:** `/editor/{project_id}`

### 3-Column Layout

```
[Left Column — 280px]  [Center Column — flex grow]  [Right Column — 300px]
AI Agent Pipeline       Video Preview + Tabs          Scene Timeline
AI Agents Panel         Chat / Edit Interface
```

---

### 3.1 TOP BAR (full width)

```
[← Back]  [Project Name]  [subtitle: Video Editor]    [⚙ Settings]  [⬇ Export Video]
```

- "Back" navigates to upload page with confirmation dialog if edits exist.
- "Export Video" triggers Render Agent. Button state: `default | loading | disabled`.
- "Settings" opens a modal with: resolution, fps, export format options.

---

### 3.2 LEFT COLUMN — AI AGENT PIPELINE + AGENTS PANEL

#### AI Agent Pipeline (top of left column)

Displays the current pipeline stage as a horizontal step indicator:

```
[Plan] → [Draft] → [Review] → [Refine] → [Export]
```

- Current active stage is highlighted.
- Completed stages show a checkmark.
- Stage labels: Plan, Draft, Review, Refine, Export.
- Stage subtexts:
  - Plan: "Analyze document structure"
  - Draft: "Generate script & visuals"
  - Review: "Fact-check content"
  - Refine: "Optimize scenes"
  - Export: "Render final video"

#### AI Agents Panel (below pipeline)

Header: "AI Agents"

Displays a card for each active agent:

```
[icon]  [Agent Name]    [Status Badge]
        [Description]
```

Agents to display:
- Planner Agent — "Analyzes document structure and creates video outline"
- Script Agent — "Generates narration text for each scene"
- Visual Agent — "Suggests visuals, charts, and animations"
- Fact Check Agent — "Verifies information using vector search"

Status Badge values: `Active` (green pulse) | `Idle` (gray) | `Error` (red)

---

### 3.3 CENTER COLUMN — VIDEO PREVIEW + TABS

#### Video Player

- Black background, 16:9 aspect ratio.
- Placeholder: camera icon + "Video Preview" text + subtitle (scene label) when no preview loaded.
- Once preview available: renders preview video in `<video>` element.
- Controls: play/pause (|| icon), scrubber bar (blue fill), timestamp `0:12 / 0:59`.

#### Tab Bar (below video player)

Three tabs: `Script` | `Visuals` | `Audio`

- Tab is underlined when active.
- Only one tab active at a time.

#### Script Tab Content

Displays for currently selected scene:
- Scene title (bold, large)
- "Estimated: {N}s | {N} words" metadata
- [↺ Regenerate] button and [🔊 Preview] button (right aligned)
- Section label: "Narration Script" + [Edit] button
- Text area showing the full narration script (read-only by default, editable after clicking Edit)
- AI Visual Suggestion card (at bottom):
  - Purple/indigo background
  - ✦ icon + "AI Visual Suggestion" label
  - Suggestion text (e.g. "Display key points as text overlay")
  - ✏ icon button (right) to apply suggestion

#### Visuals Tab Content

- Grid of visual options for the current scene.
- Each card: thumbnail + label + type badge.
- [Replace] button on each card.
- [+ Add Visual] button at bottom.

#### Audio Tab Content

- Placeholder text: "Audio settings coming soon..." (for MVP)
- In full version: audio track list with volume sliders.

#### Chat / Edit Input Bar (below tabs)

- Text input: placeholder "Ask AI to edit this scene or the entire video..."
- [Send] button (right side).
- Submits to `/api/intent` on click or Enter key.
- Shows typing indicator while agent is processing.

---

### 3.4 RIGHT COLUMN — SCENE TIMELINE

Header: "Scene Timeline" + total duration badge (e.g. "Total Duration: 59s")

Displays a vertical list of scene cards:

```
Scene [N]    [Xs]    [status badge]    [▶ play] [✏ edit]
[Scene Title]
[icon] [visual type]
```

- Scene index (1-based for display).
- Duration in seconds.
- Status badge: `ready` (green) | `draft` (orange) | `error` (red).
- ▶ button: loads scene preview in center video player.
- ✏ button: selects scene for editing, loads its content in Script/Visuals tabs.
- Visual type icon + label (Text, Chart, Image, Animation).
- Selected scene card has a highlighted border (blue).

---

## 4. SUGGESTION PANEL (Modal Overlay)

Displayed after Command Planner returns a command batch, before user approval.

```
┌─────────────────────────────────────┐
│  AI Edit Suggestion                 │
│  ─────────────────────────────────  │
│  Action: Delete text overlay        │
│  Target: "Scene Title" at 16s       │
│  Confidence: 97%                    │
│  Source: User instruction           │
│  ─────────────────────────────────  │
│  [✗ Reject]          [✓ Approve]    │
└─────────────────────────────────────┘
```

- Low confidence (< 60%) shows orange warning: "Low confidence — please review carefully"
- Batch suggestions show numbered list of all commands in batch.
- [Approve] sends POST to `/api/timeline/apply`.
- [Reject] discards batch, no timeline change.

---

## 5. LOADING AND PROGRESS STATES

### Agent Processing State
- Center column shows animated "AI is thinking..." overlay on chat input area.
- Agent status badge in left column updates to `Active` in real time.

### Preview Generation State
- Video player shows progress bar or spinner.
- Label: "Generating preview..."
- Player disabled during generation.

### Export State
- Export button shows loading spinner.
- Progress bar appears below top bar.
- Label: "Rendering final video — {percent}%"
- On complete: download button replaces export button.

---

## 6. ERROR STATES

- Agent error: red status badge + inline error message below agent card.
- Timeline mutation error: red toast notification top-right.
- Preview generation error: "Preview failed. Last preview shown." with retry button.
- Export error: "Export failed: {reason}" with retry button.

---

## 7. UNDO / VERSION HISTORY

- Top bar includes [↩ Undo] button.
- Undo reverts timeline to previous version.
- Version history accessible via [History] button (optional panel).
- Each history entry shows: version number, timestamp, description of change.

---

## 8. RESPONSIVE BEHAVIOR

- Minimum supported width: 1280px.
- Layout does not collapse to mobile view.
- Left and right columns are fixed width.
- Center column fills remaining space.

---

## 9. TECH CONSTRAINTS

- Built with Next.js + React + Tailwind CSS.
- No CSS-in-JS libraries. Tailwind utility classes only.
- Video player: HTML5 `<video>` element. No third-party video player libraries.
- No iframes for embedded content.
- All API calls use `fetch` with async/await.
- WebSocket or polling (2-second interval) for agent status and render progress updates.
