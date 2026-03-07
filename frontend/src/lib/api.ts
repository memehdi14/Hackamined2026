// API client — all fetch calls to FastAPI backend proxy
import type {
  Timeline, Project, CommandBatch, TimelineApplyResponse,
  ManuscriptPipeline, ManuscriptSection, SectionSummary, SceneBlueprint, SceneVisuals,
} from "./types";

const BASE = "/api";

// Default timeout: 120s for long-running AI/render calls
const DEFAULT_TIMEOUT_MS = 120_000;
const MAX_RETRIES = 1; // 1 retry on network / 5xx errors

// ─── Generic wrapper ────────────────────────────────────────────────────────

export interface ApiResult<T> {
  success: boolean;
  data?: T;
  error?: string;
}

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<ApiResult<T>> {
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);
    try {
      const res = await fetch(`${BASE}${path}`, {
        signal: controller.signal,
        headers: options?.body && typeof options.body === "string"
          ? { "Content-Type": "application/json", ...(options.headers as Record<string, string>) }
          : (options?.headers as Record<string, string> | undefined),
        ...options,
      });
      clearTimeout(timer);
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        const msg = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
        // Retry on 502/503/504 gateway errors
        if (attempt < MAX_RETRIES && res.status >= 502 && res.status <= 504) continue;
        return { success: false, error: msg };
      }
      const data = await res.json() as T;
      return { success: true, data };
    } catch (e: unknown) {
      clearTimeout(timer);
      const msg = (e as Error).name === "AbortError"
        ? "Request timed out — the server may be busy. Please try again."
        : (e as Error).message;
      // Retry on network errors (not aborts)
      if (attempt < MAX_RETRIES && (e as Error).name !== "AbortError") continue;
      return { success: false, error: msg };
    }
  }
  return { success: false, error: "Request failed after retries" };
}

// ─── Project ────────────────────────────────────────────────────────────────

export async function createProject(
  name: string,
  file: File,
): Promise<ApiResult<{ project_id: string; project_name: string }>> {
  const form = new FormData();
  form.append("file", file);
  form.append("project_name", name);
  try {
    const res = await fetch(`${BASE}/project/create`, { method: "POST", body: form });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      return { success: false, error: typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail) };
    }
    return { success: true, data: await res.json() };
  } catch (e: unknown) {
    return { success: false, error: (e as Error).message };
  }
}

export async function getProject(projectId: string): Promise<ApiResult<Project>> {
  return request<Project>(`/project/${projectId}`);
}

export async function getProcessingStatus(projectId: string): Promise<ApiResult<{
  status: "idle" | "processing" | "done" | "error";
  message: string;
}>> {
  return request(`/project/${projectId}/processing-status`);
}

export async function extractAudio(projectId: string): Promise<ApiResult<{
  status: string; audio_url: string; duration: number;
}>> {
  return request(`/project/${projectId}/extract-audio`, { method: "POST" });
}

// ─── Timeline ───────────────────────────────────────────────────────────────

export async function getTimeline(projectId: string): Promise<ApiResult<Timeline>> {
  return request<Timeline>(`/timeline/${projectId}`);
}

export async function applyCommands(
  projectId: string,
  batchId: string,
): Promise<ApiResult<TimelineApplyResponse>> {
  return request<TimelineApplyResponse>("/timeline/apply", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId, batch_id: batchId }),
  });
}

export async function undoTimeline(projectId: string): Promise<ApiResult<TimelineApplyResponse>> {
  return request<TimelineApplyResponse>("/timeline/undo", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId }),
  });
}

export async function generateNarration(
  projectId: string,
  sceneId: string,
): Promise<ApiResult<{ success: boolean; narration: string; new_version: number }>> {
  return request<{ success: boolean; narration: string; new_version: number }>("/timeline/generate-narration", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId, scene_id: sceneId }),
  });
}

export interface ContentDetection {
  type: "text" | "diagram" | "logo" | "object";
  content: string;
  position: string;
  confidence: number;
  editable: boolean;
  suggestion: string;
  element_id?: string;
  replaced?: boolean;
}

export async function detectContent(
  projectId: string,
  sceneId: string,
): Promise<ApiResult<{ success: boolean; detections: ContentDetection[]; frames_analyzed: number }>> {
  return request<{ success: boolean; detections: ContentDetection[]; frames_analyzed: number }>("/timeline/detect-content", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId, scene_id: sceneId }),
  });
}

// ─── Intent ─────────────────────────────────────────────────────────────────

export async function submitIntent(
  projectId: string,
  message: string,
  chatHistory?: { role: string; text: string }[],
): Promise<ApiResult<{ command_batch: CommandBatch | null; is_ambiguous: boolean; clarification_question: string | null }>> {
  return request<{ command_batch: CommandBatch | null; is_ambiguous: boolean; clarification_question: string | null }>("/intent", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId, user_message: message, chat_history: chatHistory ?? [] }),
  });
}

// ─── Preview ────────────────────────────────────────────────────────────────

export async function generatePreview(
  projectId: string,
  sceneId?: string,
): Promise<ApiResult<{ task_id: string }>> {
  const scene_ids = sceneId ? [sceneId] : [];
  return request<{ task_id: string }>("/preview/generate", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId, scene_ids, full_preview: !sceneId }),
  });
}

export async function getPreviewStatus(taskId: string): Promise<ApiResult<{
  status: string;
  progress_percent: number;
  preview_url?: string | null;
  error_message?: string | null;
}>> {
  return request(`/preview/status/${taskId}`);
}

// ─── Render ─────────────────────────────────────────────────────────────────

export async function exportVideo(
  projectId: string,
  options: { resolution?: string; fps?: number; format?: string } = {},
): Promise<ApiResult<{ task_id: string }>> {
  return request<{ task_id: string }>("/render/export", {
    method: "POST",
    body: JSON.stringify({
      project_id: projectId,
      export_format: options.format ?? "mp4",
      resolution: options.resolution,
      fps: options.fps,
    }),
  });
}

export async function getRenderStatus(taskId: string): Promise<ApiResult<{
  status: string;
  progress_percent: number;
  export_url?: string | null;
  error_message?: string | null;
}>> {
  return request(`/render/status/${taskId}`);
}

// ─── Manuscript Pipeline ─────────────────────────────────────────────────────

export async function startManuscriptPipeline(
  projectId: string,
  manuscriptText: string,
): Promise<ApiResult<{ status: string; sections: ManuscriptSection[] }>> {
  return request(`/manuscript/${projectId}/start`, {
    method: "POST",
    body: JSON.stringify({ manuscript_text: manuscriptText }),
  });
}

export async function getManuscriptPipeline(projectId: string): Promise<ApiResult<ManuscriptPipeline>> {
  return request<ManuscriptPipeline>(`/manuscript/${projectId}`);
}

export async function uploadPdfToManuscript(
  projectId: string,
  file: File,
): Promise<ApiResult<{ status: string; sections: ManuscriptSection[]; pdf_metadata: { page_count: number; title: string; author: string }; extracted_length: number }>> {
  const form = new FormData();
  form.append("file", file);
  try {
    const res = await fetch(`${BASE}/manuscript/${projectId}/upload-pdf`, { method: "POST", body: form });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      return { success: false, error: typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail) };
    }
    return { success: true, data: await res.json() };
  } catch (e: unknown) {
    return { success: false, error: (e as Error).message };
  }
}

export async function patchSection(
  projectId: string,
  sectionId: string,
  patch: Partial<Pick<ManuscriptSection, "title" | "content" | "approved" | "notes">>,
): Promise<ApiResult<ManuscriptSection>> {
  return request<ManuscriptSection>(`/manuscript/${projectId}/sections/${sectionId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export async function reorderSections(
  projectId: string,
  orderedIds: string[],
): Promise<ApiResult<{ sections: ManuscriptSection[] }>> {
  return request(`/manuscript/${projectId}/sections/reorder`, {
    method: "POST",
    body: JSON.stringify({ ordered_ids: orderedIds }),
  });
}

export async function approveSections(
  projectId: string,
): Promise<ApiResult<{ status: string; summaries: SectionSummary[] }>> {
  return request(`/manuscript/${projectId}/sections/approve`, { method: "POST", body: "{}" });
}

export async function patchSummary(
  projectId: string,
  summaryId: string,
  patch: Partial<Pick<SectionSummary, "summary" | "key_points" | "suggested_duration" | "tone" | "depth" | "approved" | "notes">>,
): Promise<ApiResult<SectionSummary>> {
  return request<SectionSummary>(`/manuscript/${projectId}/summaries/${summaryId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export async function regenerateSummary(
  projectId: string,
  summaryId: string,
): Promise<ApiResult<SectionSummary>> {
  return request<SectionSummary>(`/manuscript/${projectId}/summaries/regenerate/${summaryId}`, {
    method: "POST",
    body: "{}",
  });
}

export async function approveSummaries(
  projectId: string,
): Promise<ApiResult<{ status: string; blueprints: SceneBlueprint[] }>> {
  return request(`/manuscript/${projectId}/summaries/approve`, { method: "POST", body: "{}" });
}

export async function patchBlueprint(
  projectId: string,
  blueprintId: string,
  patch: Partial<Pick<SceneBlueprint, "scene_title" | "narration_script" | "on_screen_text" | "visual_approach" | "duration" | "transition_in" | "transition_out" | "approved" | "notes">>,
): Promise<ApiResult<SceneBlueprint>> {
  return request<SceneBlueprint>(`/manuscript/${projectId}/blueprints/${blueprintId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export async function regenerateBlueprint(
  projectId: string,
  blueprintId: string,
): Promise<ApiResult<SceneBlueprint>> {
  return request<SceneBlueprint>(`/manuscript/${projectId}/blueprints/regenerate/${blueprintId}`, {
    method: "POST",
    body: "{}",
  });
}

export async function approveBlueprints(
  projectId: string,
): Promise<ApiResult<{ status: string; scene_visuals: SceneVisuals[] }>> {
  return request(`/manuscript/${projectId}/blueprints/approve`, { method: "POST", body: "{}" });
}

export async function patchVisuals(
  projectId: string,
  visualsId: string,
  patch: Record<string, unknown>,
): Promise<ApiResult<SceneVisuals>> {
  return request<SceneVisuals>(`/manuscript/${projectId}/visuals/${visualsId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export async function regenerateVisuals(
  projectId: string,
  visualsId: string,
): Promise<ApiResult<SceneVisuals>> {
  return request<SceneVisuals>(`/manuscript/${projectId}/visuals/regenerate/${visualsId}`, {
    method: "POST",
    body: "{}",
  });
}

export async function approveVisuals(
  projectId: string,
): Promise<ApiResult<{ status: string }>> {
  return request(`/manuscript/${projectId}/visuals/approve`, { method: "POST", body: "{}" });
}

export async function finalizeManuscriptPipeline(
  projectId: string,
): Promise<ApiResult<{ status: string; editor_url: string; scene_count: number; total_duration: number }>> {
  return request(`/manuscript/${projectId}/finalize`, { method: "POST", body: "{}" });
}

export async function generateManuscriptVideo(
  projectId: string,
): Promise<ApiResult<{ status: string; message: string }>> {
  return request(`/manuscript/${projectId}/generate-video`, { method: "POST", body: "{}" });
}

export async function fastTrackPipeline(
  projectId: string,
): Promise<ApiResult<{ status: string; message: string; editor_url?: string; scene_count?: number; total_duration?: number }>> {
  return request(`/manuscript/${projectId}/fast-track`, { method: "POST", body: "{}" });
}
