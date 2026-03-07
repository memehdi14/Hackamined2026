// TypeScript types for StoryHack — mirrors Pydantic models exactly

export interface Resolution {
  width: number;
  height: number;
}

export interface Position {
  x: number;
  y: number;
}

export interface Size {
  width: number;
  height: number;
}

export interface TextStyle {
  font_size: number;
  font_family: string;
  color: string;
  background_color: string;
  bold: boolean;
  italic: boolean;
  alignment: "left" | "center" | "right";
}

export interface TransitionObject {
  transition_type: "cut" | "fade" | "dissolve" | "wipe_left" | "wipe_right";
  duration: number;
}

export interface SceneTransitions {
  in: TransitionObject | null;
  out: TransitionObject | null;
}

export interface Clip {
  clip_id: string;
  source_file: string;
  source_start: number;
  source_end: number;
  timeline_start: number;
  timeline_end: number;
  volume: number;
  playback_rate: number;
  muted: boolean;
}

export interface TextOverlay {
  text_id: string;
  content: string;
  start_time: number;
  end_time: number;
  position: Position;
  style: TextStyle;
  animation: "none" | "fade_in" | "slide_in" | "typewriter";
  source_reference: string;
}

export interface ImageOverlay {
  image_id: string;
  file_path: string;
  source?: string;         // display URL or path used by components
  label?: string;          // display label used by components
  start_time: number;
  end_time: number;
  position: Position;
  size: Size;
  opacity: number;
  source_reference: string;
}

export interface AudioTrack {
  audio_id: string;
  track_id?: string;       // alias used by components
  file_path: string;
  source?: string;         // alias for file_path used by components
  start_time: number;
  end_time: number;
  volume: number;
  fade_in: number;
  fade_out: number;
  loop: boolean;
  audio_type: "background_music" | "voiceover" | "sound_effect";
  type?: string;           // alias for audio_type used by components
}

export interface EffectParameters {
  intensity: number;
  direction?: string | null;
  from_value?: number | null;
  to_value?: number | null;
}

export interface Effect {
  effect_id: string;
  effect_type: "zoom" | "pan" | "blur" | "brightness" | "contrast" | "grayscale" | "vignette" | "sepia" | "vintage" | "warm" | "cool";
  start_time: number;
  end_time: number;
  parameters: EffectParameters;
}

export interface DetectedElement {
  element_id: string;
  element_type: "text" | "diagram" | "logo" | "object";
  content: string;
  original_content: string;
  position: string;
  confidence: number;
  editable: boolean;
  suggestion: string;
  replaced: boolean;
  replacement_overlay_id?: string | null;
}

export interface Scene {
  scene_id: string;
  scene_index: number;
  label: string;
  status: "ready" | "draft" | "error";
  start_time: number;
  end_time: number;
  duration: number;
  source_reference: string;
  clips: Clip[];
  text_overlays: TextOverlay[];
  image_overlays: ImageOverlay[];
  effects: Effect[];
  transitions: SceneTransitions;
  detected_elements: DetectedElement[];
  narration_script: string;
  visual_type: "text" | "image" | "chart" | "animation" | "video_clip";
  tone: "technical" | "conversational" | "formal" | "beginner";
  depth_level: "expert" | "intermediate" | "beginner";
  confidence: number;
  version_history: unknown[];
  // Additional fields used by agent/AI
  ai_suggestion?: string | null;
  clip_source?: string | null;
  clip_start?: number | null;
  clip_end?: number | null;
  audio_tracks?: AudioTrack[];   // scene-level audio
}

export interface TimelineVersion {
  version: number;
  timestamp: string;
  created_at?: string;     // alias for timestamp used by components
  changed_by: string;
  description?: string;    // human-readable change summary
  commands_applied: unknown[];
  snapshot: Partial<Timeline>;
}

export interface Timeline {
  timeline_id: string;
  project_name: string;
  source_document: string;
  created_at: string;
  updated_at: string;
  version: number;
  total_duration: number;
  resolution: Resolution;
  fps: number;
  scenes: Scene[];
  global_audio: AudioTrack[];
  timeline_history: TimelineVersion[];
  versions?: TimelineVersion[];  // alias used by components
}

export interface EditCommand {
  command_id: string;
  command_type: string;
  action?: string;         // alias for command_type used by components
  target_id: string;
  target?: string;         // alias for target_id used by components
  target_type: "scene" | "clip" | "text" | "image" | "audio" | "effect";
  parameters: Record<string, unknown>;
  source_reference: string;
  confidence: number;
  generated_by: string;
  requires_approval: boolean;
}

export interface CommandBatch {
  batch_id: string;
  commands: EditCommand[];
  description: string;
  requires_approval: boolean;
  confidence: number;
  source_reference: string;
}

export interface IntentObject {
  intent_id: string;
  action: string;
  target_type: string;
  time_reference: { start: number | null; end: number | null };
  target_hint: string;
  additional_params: Record<string, unknown>;
  is_ambiguous: boolean;
  clarification_question: string | null;
  confidence: number;
  source_reference: string;
}

export interface IntentResponse {
  is_ambiguous: boolean;
  clarification_question: string | null;
  command_batch: CommandBatch | null;
  intent: IntentObject | null;
}

export interface TimelineApplyResponse {
  success: boolean;
  new_version: number;
  affected_scene_ids: string[];
  preview_invalidated: boolean;
  error?: string;
}

export interface PreviewStatus {
  task_id: string;
  status: "queued" | "processing" | "complete" | "error";
  progress_percent: number;
  preview_url: string | null;
  error_message: string | null;
}

export interface RenderStatus {
  task_id: string;
  status: "queued" | "processing" | "complete" | "error";
  progress_percent: number;
  export_url: string | null;
  file_size_bytes: number | null;
  error_message: string | null;
}

export interface Project {
  project_id: string;
  metadata: { project_name: string; source_file_path: string; created_at: string };
  timeline_summary: Partial<Timeline>;
}

export type AgentStatusType = "active" | "idle" | "ready" | "error";

export interface AgentStatus {
  name: string;
  status: AgentStatusType;
  description: string;
}

export type PipelineStage = "idle" | "plan" | "draft" | "review" | "refine" | "export";

// ─── Manuscript-to-Video Pipeline ──────────────────────────────────────────

export interface ManuscriptSection {
  section_id: string;
  order: number;
  title: string;
  content: string;
  word_count: number;
  approved: boolean;
  user_edited: boolean;
  notes: string;
}

export interface SectionSummary {
  summary_id: string;
  section_id: string;
  section_title: string;
  summary: string;
  key_points: string[];
  suggested_duration: number;
  tone: "technical" | "conversational" | "formal" | "beginner";
  depth: "expert" | "intermediate" | "beginner";
  approved: boolean;
  user_edited: boolean;
  notes: string;
}

export interface SceneBlueprint {
  blueprint_id: string;
  section_id: string;
  scene_title: string;
  narration_script: string;
  on_screen_text: string[];
  visual_approach: "images" | "direct_video";
  duration: number;
  transition_in: string;
  transition_out: string;
  approved: boolean;
  user_edited: boolean;
  notes: string;
}

export interface ImageAsset {
  asset_id: string;
  prompt: string;
  file_path: string | null;
  status: "pending" | "generating" | "ready" | "failed";
  display_duration: number;
  order: number;
  user_overridden: boolean;
  custom_file_path: string | null;
}

export interface VideoAsset {
  asset_id: string;
  prompt: string;
  file_path: string | null;
  status: "pending" | "generating" | "ready" | "failed";
  user_overridden: boolean;
  custom_file_path: string | null;
}

export interface SceneVisuals {
  visuals_id: string;
  blueprint_id: string;
  section_id: string;
  visual_approach: "images" | "direct_video";
  image_assets: ImageAsset[];
  video_asset: VideoAsset | null;
  approach_locked: boolean;
  approved: boolean;
  notes: string;
}

export type ManuscriptPipelineStatus =
  | "pending"
  | "sections"
  | "summaries"
  | "scenes"
  | "visuals"
  | "generating"
  | "fast-tracking"
  | "finalizing"
  | "complete"
  | "error";

export interface ManuscriptPipeline {
  pipeline_id: string;
  project_id: string;
  manuscript_text: string;
  status: ManuscriptPipelineStatus;
  error_message: string | null;
  sections: ManuscriptSection[];
  summaries: SectionSummary[];
  blueprints: SceneBlueprint[];
  scene_visuals: SceneVisuals[];
  sections_approved: boolean;
  summaries_approved: boolean;
  blueprints_approved: boolean;
  visuals_approved: boolean;
  created_at: string;
  updated_at: string;
}
