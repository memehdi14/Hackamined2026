"use client";
/**
 * ManuscriptPipelinePanel
 *
 * Full pipeline: manuscript text → sections → summaries → scene blueprints
 *                → visual prompts → timeline (→ standard editor for further editing)
 *
 * HITL at every stage: each AI-generated item is editable, re-rollable,
 * and requires explicit approval before advancing.
 */
import { useState, useCallback } from "react";
import type {
  ManuscriptPipeline,
  ManuscriptSection,
  SectionSummary,
  SceneBlueprint,
  SceneVisuals,
} from "@/lib/types";
import {
  startManuscriptPipeline,
  getManuscriptPipeline,
  patchSection,
  reorderSections,
  approveSections,
  patchSummary,
  regenerateSummary,
  approveSummaries,
  patchBlueprint,
  regenerateBlueprint,
  approveBlueprints,
  patchVisuals,
  regenerateVisuals,
  approveVisuals,
  finalizeManuscriptPipeline,
} from "@/lib/api";
import { useRouter } from "next/navigation";

// ─── Shared components ───────────────────────────────────────────────────────

function StageHeader({
  stage,
  current,
  label,
}: {
  stage: number;
  current: number;
  label: string;
}) {
  const done = stage < current;
  const active = stage === current;
  return (
    <div
      className={`flex items-center gap-2 text-xs font-semibold uppercase tracking-wider ${
        active ? "text-ink" : done ? "text-green-500" : "text-ink-muted"
      }`}
    >
      <span
        className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
          active
            ? "bg-ink text-white"
            : done
            ? "bg-green-500 text-white"
            : "bg-surface-hover text-ink-muted border border-surface-border"
        }`}
      >
        {done ? "✓" : stage}
      </span>
      {label}
    </div>
  );
}

function EditableText({
  value,
  onChange,
  multiline = false,
  placeholder,
  className = "",
}: {
  value: string;
  onChange: (v: string) => void;
  multiline?: boolean;
  placeholder?: string;
  className?: string;
}) {
  if (multiline) {
    return (
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={4}
        className={`w-full bg-surface-200 border border-surface-border rounded px-2 py-1.5 text-sm text-ink resize-none focus:outline-none focus:border-ink-muted ${className}`}
      />
    );
  }
  return (
    <input
      type="text"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      className={`w-full bg-surface-200 border border-surface-border rounded px-2 py-1 text-sm text-ink focus:outline-none focus:border-ink-muted ${className}`}
    />
  );
}

function Spinner() {
  return (
    <svg
      className="animate-spin h-4 w-4 text-ink-muted"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8v8H4z"
      />
    </svg>
  );
}

// ─── Stage gates progress bar ────────────────────────────────────────────────

const STAGE_LABELS = [
  "Input",
  "Sections",
  "Summaries",
  "Blueprints",
  "Visuals",
  "Done",
];

function PipelineProgress({ currentStage }: { currentStage: number }) {
  return (
    <div className="flex items-center gap-0 mb-6">
      {STAGE_LABELS.map((label, i) => (
        <div key={label} className="flex-1 flex flex-col items-center">
          <div className="flex items-center w-full">
            <div
              className={`flex-1 h-px ${
                i === 0
                  ? "opacity-0"
                  : i <= currentStage
                  ? "bg-ink"
                  : "bg-surface-border"
              }`}
            />
            <div
              className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold shrink-0 ${
                i < currentStage
                  ? "bg-green-500 text-white"
                  : i === currentStage
                  ? "bg-ink text-white ring-4 ring-ink/10"
                  : "bg-surface-hover text-ink-muted border border-surface-border"
              }`}
            >
              {i < currentStage ? "✓" : i + 1}
            </div>
            <div
              className={`flex-1 h-px ${
                i === STAGE_LABELS.length - 1
                  ? "opacity-0"
                  : i < currentStage
                  ? "bg-ink"
                  : "bg-surface-border"
              }`}
            />
          </div>
          <span
            className={`text-[9px] mt-1 font-medium ${
              i === currentStage ? "text-ink" : "text-ink-muted"
            }`}
          >
            {label}
          </span>
        </div>
      ))}
    </div>
  );
}

// ─── Main Panel ──────────────────────────────────────────────────────────────

interface Props {
  projectId: string;
  onFinalize?: () => void;
}

export default function ManuscriptPipelinePanel({ projectId, onFinalize }: Props) {
  const router = useRouter();
  const [pipeline, setPipeline] = useState<ManuscriptPipeline | null>(null);
  const [manuscriptText, setManuscriptText] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingItemId, setLoadingItemId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Local edit state — keyed by item id
  const [sectionEdits, setSectionEdits] = useState<Record<string, { title: string; content: string }>>({});
  const [summaryEdits, setSummaryEdits] = useState<Record<string, { summary: string; key_points: string; duration: string }>>({});
  const [blueprintEdits, setBlueprintEdits] = useState<Record<string, { title: string; narration: string; on_screen: string; duration: string; approach: "images" | "direct_video" }>>({});
  const [visualEdits, setVisualEdits] = useState<Record<string, string>>({}); // asset_id → prompt

  // ── compute current stage index ──
  function stageIndex(): number {
    if (!pipeline) return 0;
    const st = pipeline.status;
    if (st === "sections") return 1;
    if (st === "summaries") return 2;
    if (st === "scenes") return 3;
    if (st === "visuals" || st === "generating") return 4;
    if (st === "complete") return 5;
    return 0;
  }

  // ── 0. Input stage: start ──
  const handleStart = useCallback(async () => {
    if (!manuscriptText.trim()) return;
    setLoading(true);
    setError(null);
    const res = await startManuscriptPipeline(projectId, manuscriptText);
    setLoading(false);
    if (!res.success) {
      setError(res.error ?? "Failed to start pipeline");
      return;
    }
    // Reload full pipeline state
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
  }, [projectId, manuscriptText]);

  // ── Stage 1: Section save ──
  const handleSaveSection = useCallback(async (s: ManuscriptSection) => {
    const edits = sectionEdits[s.section_id];
    if (!edits) return;
    setLoadingItemId(s.section_id);
    await patchSection(projectId, s.section_id, {
      title: edits.title,
      content: edits.content,
    });
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setSectionEdits((p) => { const n = { ...p }; delete n[s.section_id]; return n; });
    setLoadingItemId(null);
  }, [projectId, sectionEdits]);

  const handleApproveSections = useCallback(async () => {
    setLoading(true);
    setError(null);
    const res = await approveSections(projectId);
    setLoading(false);
    if (!res.success) { setError(res.error ?? "Failed"); return; }
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
  }, [projectId]);

  // ── Stage 2: Summary save / regenerate ──
  const handleSaveSummary = useCallback(async (sm: SectionSummary) => {
    const edits = summaryEdits[sm.summary_id];
    if (!edits) return;
    setLoadingItemId(sm.summary_id);
    await patchSummary(projectId, sm.summary_id, {
      summary: edits.summary,
      key_points: edits.key_points.split("\n").map((l) => l.trim()).filter(Boolean),
      suggested_duration: parseFloat(edits.duration) || sm.suggested_duration,
    });
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setSummaryEdits((p) => { const n = { ...p }; delete n[sm.summary_id]; return n; });
    setLoadingItemId(null);
  }, [projectId, summaryEdits]);

  const handleRegenSummary = useCallback(async (sm: SectionSummary) => {
    setLoadingItemId(sm.summary_id);
    await regenerateSummary(projectId, sm.summary_id);
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setLoadingItemId(null);
  }, [projectId]);

  const handleApproveSummaries = useCallback(async () => {
    setLoading(true);
    const res = await approveSummaries(projectId);
    setLoading(false);
    if (!res.success) { setError(res.error ?? "Failed"); return; }
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
  }, [projectId]);

  // ── Stage 3: Blueprint save / regenerate ──
  const handleSaveBlueprint = useCallback(async (bp: SceneBlueprint) => {
    const edits = blueprintEdits[bp.blueprint_id];
    if (!edits) return;
    setLoadingItemId(bp.blueprint_id);
    await patchBlueprint(projectId, bp.blueprint_id, {
      scene_title: edits.title,
      narration_script: edits.narration,
      on_screen_text: edits.on_screen.split("\n").map((l) => l.trim()).filter(Boolean),
      duration: parseFloat(edits.duration) || bp.duration,
      visual_approach: edits.approach,
    });
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setBlueprintEdits((p) => { const n = { ...p }; delete n[bp.blueprint_id]; return n; });
    setLoadingItemId(null);
  }, [projectId, blueprintEdits]);

  const handleRegenBlueprint = useCallback(async (bp: SceneBlueprint) => {
    setLoadingItemId(bp.blueprint_id);
    await regenerateBlueprint(projectId, bp.blueprint_id);
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setLoadingItemId(null);
  }, [projectId]);

  const handleApproveBlueprints = useCallback(async () => {
    setLoading(true);
    const res = await approveBlueprints(projectId);
    setLoading(false);
    if (!res.success) { setError(res.error ?? "Failed"); return; }
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
  }, [projectId]);

  // ── Stage 4: Visuals save / regenerate ──
  const handleSaveVisualPrompt = useCallback(async (sv: SceneVisuals) => {
    const updatedImages = sv.image_assets.map((asset) => ({
      asset_id: asset.asset_id,
      prompt: visualEdits[asset.asset_id] ?? asset.prompt,
    }));
    setLoadingItemId(sv.visuals_id);
    await patchVisuals(projectId, sv.visuals_id, { image_assets: updatedImages });
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setVisualEdits((p) => {
      const n = { ...p };
      sv.image_assets.forEach((a) => delete n[a.asset_id]);
      return n;
    });
    setLoadingItemId(null);
  }, [projectId, visualEdits]);

  const handleRegenVisuals = useCallback(async (sv: SceneVisuals) => {
    setLoadingItemId(sv.visuals_id);
    await regenerateVisuals(projectId, sv.visuals_id);
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setLoadingItemId(null);
  }, [projectId]);

  const handleToggleApproach = useCallback(async (sv: SceneVisuals) => {
    setLoadingItemId(sv.visuals_id);
    const newApproach = sv.visual_approach === "images" ? "direct_video" : "images";
    await patchVisuals(projectId, sv.visuals_id, { visual_approach: newApproach });
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
    setLoadingItemId(null);
  }, [projectId]);

  const handleApproveVisuals = useCallback(async () => {
    setLoading(true);
    const res = await approveVisuals(projectId);
    setLoading(false);
    if (!res.success) { setError(res.error ?? "Failed"); return; }
    const pl = await getManuscriptPipeline(projectId);
    if (pl.success && pl.data) setPipeline(pl.data);
  }, [projectId]);

  // ── Finalize → open editor ──
  const handleFinalize = useCallback(async () => {
    setLoading(true);
    const res = await finalizeManuscriptPipeline(projectId);
    setLoading(false);
    if (!res.success) { setError(res.error ?? "Finalization failed"); return; }
    // Reload timeline in the editor and refresh page
    onFinalize?.();
    router.refresh();
  }, [projectId, router, onFinalize]);

  const si = stageIndex();

  // ════════════════════════════════════════════════════════════════════════════
  // Render
  // ════════════════════════════════════════════════════════════════════════════
  return (
    <div className="flex flex-col gap-4 p-4 overflow-y-auto h-full">
      <div>
        <h2 className="text-sm font-semibold text-ink mb-1">
          Manuscript → Video Pipeline
        </h2>
        <p className="text-xs text-ink-muted">
          Paste your manuscript below. AI generates sections, summaries, scene blueprints,
          and visual prompts — you review and edit at every step.
        </p>
      </div>

      <PipelineProgress currentStage={si} />

      {error && (
        <div className="bg-red-900/30 border border-red-700 rounded p-2 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* ── Stage 0: Input ── */}
      {si === 0 && (
        <div className="flex flex-col gap-3">
          <textarea
            value={manuscriptText}
            onChange={(e) => setManuscriptText(e.target.value)}
            placeholder="Paste your manuscript, article, or script here…"
            rows={12}
            className="w-full bg-surface-200 border border-surface-border rounded px-3 py-2 text-sm text-ink resize-none focus:outline-none focus:border-ink-muted"
          />
          <button
            onClick={handleStart}
            disabled={loading || !manuscriptText.trim()}
            className="self-end flex items-center gap-2 px-4 py-2 bg-ink text-white rounded text-sm font-medium
              disabled:opacity-40 hover:bg-opacity-90 transition-colors"
          >
            {loading && <Spinner />}
            Generate Sections
          </button>
        </div>
      )}

      {/* ── Stage 1: Sections ── */}
      {si === 1 && pipeline && (
        <div className="flex flex-col gap-3">
          <StageHeader stage={1} current={si} label="Review Sections" />
          <p className="text-xs text-ink-muted">
            Edit titles/content, drag to reorder, then approve all to generate summaries.
          </p>
          {pipeline.sections.map((s) => {
            const editing = sectionEdits[s.section_id];
            return (
              <div
                key={s.section_id}
                className="border border-surface-border rounded-lg p-3 flex flex-col gap-2 bg-surface-100"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-ink-muted">
                    §{s.order + 1}
                  </span>
                  {s.approved && (
                    <span className="text-[10px] bg-green-900/40 text-green-400 px-1.5 py-0.5 rounded">
                      Approved
                    </span>
                  )}
                </div>
                {editing ? (
                  <>
                    <EditableText
                      value={editing.title}
                      onChange={(v) =>
                        setSectionEdits((p) => ({
                          ...p,
                          [s.section_id]: { ...p[s.section_id], title: v },
                        }))
                      }
                      placeholder="Section title"
                    />
                    <EditableText
                      value={editing.content}
                      onChange={(v) =>
                        setSectionEdits((p) => ({
                          ...p,
                          [s.section_id]: { ...p[s.section_id], content: v },
                        }))
                      }
                      multiline
                      placeholder="Section content"
                    />
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() =>
                          setSectionEdits((p) => {
                            const n = { ...p };
                            delete n[s.section_id];
                            return n;
                          })
                        }
                        className="text-xs text-ink-muted hover:text-ink"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleSaveSection(s)}
                        disabled={loadingItemId === s.section_id}
                        className="flex items-center gap-1 px-3 py-1 bg-ink text-white rounded text-xs"
                      >
                        {loadingItemId === s.section_id && <Spinner />}
                        Save
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="text-sm font-medium text-ink">{s.title}</p>
                    <p className="text-xs text-ink-muted line-clamp-3">{s.content}</p>
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() =>
                          setSectionEdits((p) => ({
                            ...p,
                            [s.section_id]: { title: s.title, content: s.content },
                          }))
                        }
                        className="text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() =>
                          patchSection(projectId, s.section_id, {
                            approved: !s.approved,
                          }).then(() =>
                            getManuscriptPipeline(projectId).then(
                              (r) => r.success && r.data && setPipeline(r.data)
                            )
                          )
                        }
                        className={`text-xs rounded px-2 py-0.5 border ${
                          s.approved
                            ? "border-green-600 text-green-400"
                            : "border-surface-border text-ink-muted hover:border-green-600 hover:text-green-400"
                        }`}
                      >
                        {s.approved ? "✓ Approved" : "Approve"}
                      </button>
                    </div>
                  </>
                )}
              </div>
            );
          })}
          <button
            onClick={handleApproveSections}
            disabled={loading}
            className="self-end flex items-center gap-2 px-4 py-2 bg-ink text-white rounded text-sm font-medium disabled:opacity-40"
          >
            {loading && <Spinner />}
            Approve All → Generate Summaries
          </button>
        </div>
      )}

      {/* ── Stage 2: Summaries ── */}
      {si === 2 && pipeline && (
        <div className="flex flex-col gap-3">
          <StageHeader stage={2} current={si} label="Review Summaries" />
          <p className="text-xs text-ink-muted">
            Edit the AI summaries and key points. Re-roll any summary with one click.
          </p>
          {pipeline.summaries.map((sm) => {
            const editing = summaryEdits[sm.summary_id];
            return (
              <div
                key={sm.summary_id}
                className="border border-surface-border rounded-lg p-3 flex flex-col gap-2 bg-surface-100"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-ink">{sm.section_title}</p>
                  <div className="flex items-center gap-1">
                    <span className="text-[10px] text-ink-muted bg-surface-hover px-1.5 py-0.5 rounded">
                      {sm.tone}
                    </span>
                    <span className="text-[10px] text-ink-muted bg-surface-hover px-1.5 py-0.5 rounded">
                      {sm.suggested_duration}s
                    </span>
                  </div>
                </div>
                {editing ? (
                  <>
                    <EditableText
                      value={editing.summary}
                      onChange={(v) =>
                        setSummaryEdits((p) => ({
                          ...p,
                          [sm.summary_id]: { ...p[sm.summary_id], summary: v },
                        }))
                      }
                      multiline
                      placeholder="Summary"
                    />
                    <EditableText
                      value={editing.key_points}
                      onChange={(v) =>
                        setSummaryEdits((p) => ({
                          ...p,
                          [sm.summary_id]: { ...p[sm.summary_id], key_points: v },
                        }))
                      }
                      multiline
                      placeholder="Key points (one per line)"
                    />
                    <div className="flex gap-2 items-center">
                      <label className="text-xs text-ink-muted">Duration (s):</label>
                      <input
                        type="number"
                        value={editing.duration}
                        onChange={(e) =>
                          setSummaryEdits((p) => ({
                            ...p,
                            [sm.summary_id]: { ...p[sm.summary_id], duration: e.target.value },
                          }))
                        }
                        className="w-16 bg-surface-200 border border-surface-border rounded px-2 py-0.5 text-xs text-ink"
                      />
                    </div>
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() =>
                          setSummaryEdits((p) => {
                            const n = { ...p };
                            delete n[sm.summary_id];
                            return n;
                          })
                        }
                        className="text-xs text-ink-muted hover:text-ink"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleSaveSummary(sm)}
                        disabled={loadingItemId === sm.summary_id}
                        className="flex items-center gap-1 px-3 py-1 bg-ink text-white rounded text-xs"
                      >
                        {loadingItemId === sm.summary_id && <Spinner />}
                        Save
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="text-xs text-ink-muted">{sm.summary}</p>
                    <ul className="list-disc list-inside text-xs text-ink-muted space-y-0.5">
                      {sm.key_points.map((kp, i) => (
                        <li key={i}>{kp}</li>
                      ))}
                    </ul>
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() => handleRegenSummary(sm)}
                        disabled={loadingItemId === sm.summary_id}
                        className="flex items-center gap-1 text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                      >
                        {loadingItemId === sm.summary_id ? <Spinner /> : "↺"}
                        Re-roll
                      </button>
                      <button
                        onClick={() =>
                          setSummaryEdits((p) => ({
                            ...p,
                            [sm.summary_id]: {
                              summary: sm.summary,
                              key_points: sm.key_points.join("\n"),
                              duration: String(sm.suggested_duration),
                            },
                          }))
                        }
                        className="text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() =>
                          patchSummary(projectId, sm.summary_id, {
                            approved: !sm.approved,
                          }).then(() =>
                            getManuscriptPipeline(projectId).then(
                              (r) => r.success && r.data && setPipeline(r.data)
                            )
                          )
                        }
                        className={`text-xs rounded px-2 py-0.5 border ${
                          sm.approved
                            ? "border-green-600 text-green-400"
                            : "border-surface-border text-ink-muted hover:border-green-600 hover:text-green-400"
                        }`}
                      >
                        {sm.approved ? "✓ Approved" : "Approve"}
                      </button>
                    </div>
                  </>
                )}
              </div>
            );
          })}
          <button
            onClick={handleApproveSummaries}
            disabled={loading}
            className="self-end flex items-center gap-2 px-4 py-2 bg-ink text-white rounded text-sm font-medium disabled:opacity-40"
          >
            {loading && <Spinner />}
            Approve All → Build Scenes
          </button>
        </div>
      )}

      {/* ── Stage 3: Blueprints ── */}
      {si === 3 && pipeline && (
        <div className="flex flex-col gap-3">
          <StageHeader stage={3} current={si} label="Review Scene Blueprints" />
          <p className="text-xs text-ink-muted">
            Tweak narration scripts, on-screen text, duration, and visual approach per scene.
          </p>
          {pipeline.blueprints.map((bp) => {
            const editing = blueprintEdits[bp.blueprint_id];
            return (
              <div
                key={bp.blueprint_id}
                className="border border-surface-border rounded-lg p-3 flex flex-col gap-2 bg-surface-100"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-ink">{bp.scene_title}</p>
                  <span
                    className={`text-[10px] rounded px-1.5 py-0.5 font-medium ${
                      bp.visual_approach === "images"
                        ? "bg-blue-900/30 text-blue-300"
                        : "bg-purple-900/30 text-purple-300"
                    }`}
                  >
                    {bp.visual_approach === "images" ? "Images" : "Direct Video"}
                  </span>
                </div>
                {editing ? (
                  <>
                    <EditableText
                      value={editing.title}
                      onChange={(v) =>
                        setBlueprintEdits((p) => ({
                          ...p,
                          [bp.blueprint_id]: { ...p[bp.blueprint_id], title: v },
                        }))
                      }
                      placeholder="Scene title"
                    />
                    <EditableText
                      value={editing.narration}
                      onChange={(v) =>
                        setBlueprintEdits((p) => ({
                          ...p,
                          [bp.blueprint_id]: { ...p[bp.blueprint_id], narration: v },
                        }))
                      }
                      multiline
                      placeholder="Narration script"
                    />
                    <EditableText
                      value={editing.on_screen}
                      onChange={(v) =>
                        setBlueprintEdits((p) => ({
                          ...p,
                          [bp.blueprint_id]: { ...p[bp.blueprint_id], on_screen: v },
                        }))
                      }
                      multiline
                      placeholder="On-screen text (one per line)"
                    />
                    <div className="flex gap-3 items-center flex-wrap">
                      <div className="flex items-center gap-1">
                        <label className="text-xs text-ink-muted">Duration:</label>
                        <input
                          type="number"
                          value={editing.duration}
                          onChange={(e) =>
                            setBlueprintEdits((p) => ({
                              ...p,
                              [bp.blueprint_id]: { ...p[bp.blueprint_id], duration: e.target.value },
                            }))
                          }
                          className="w-16 bg-surface-200 border border-surface-border rounded px-2 py-0.5 text-xs"
                        />
                        <span className="text-xs text-ink-muted">s</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <label className="text-xs text-ink-muted">Visuals:</label>
                        <select
                          value={editing.approach}
                          onChange={(e) =>
                            setBlueprintEdits((p) => ({
                              ...p,
                              [bp.blueprint_id]: {
                                ...p[bp.blueprint_id],
                                approach: e.target.value as "images" | "direct_video",
                              },
                            }))
                          }
                          className="bg-surface-200 border border-surface-border rounded px-2 py-0.5 text-xs text-ink"
                        >
                          <option value="images">Images Slideshow</option>
                          <option value="direct_video">Direct Video Gen</option>
                        </select>
                      </div>
                    </div>
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() =>
                          setBlueprintEdits((p) => {
                            const n = { ...p };
                            delete n[bp.blueprint_id];
                            return n;
                          })
                        }
                        className="text-xs text-ink-muted hover:text-ink"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleSaveBlueprint(bp)}
                        disabled={loadingItemId === bp.blueprint_id}
                        className="flex items-center gap-1 px-3 py-1 bg-ink text-white rounded text-xs"
                      >
                        {loadingItemId === bp.blueprint_id && <Spinner />}
                        Save
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="text-xs text-ink-muted line-clamp-3">{bp.narration_script}</p>
                    <div className="flex flex-wrap gap-1">
                      {bp.on_screen_text.map((t, i) => (
                        <span
                          key={i}
                          className="text-[10px] bg-surface-hover rounded px-1.5 py-0.5 text-ink-muted"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                    <p className="text-[10px] text-ink-muted">{bp.duration}s</p>
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() => handleRegenBlueprint(bp)}
                        disabled={loadingItemId === bp.blueprint_id}
                        className="flex items-center gap-1 text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                      >
                        {loadingItemId === bp.blueprint_id ? <Spinner /> : "↺"}
                        Re-roll
                      </button>
                      <button
                        onClick={() =>
                          setBlueprintEdits((p) => ({
                            ...p,
                            [bp.blueprint_id]: {
                              title: bp.scene_title,
                              narration: bp.narration_script,
                              on_screen: bp.on_screen_text.join("\n"),
                              duration: String(bp.duration),
                              approach: bp.visual_approach,
                            },
                          }))
                        }
                        className="text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() =>
                          patchBlueprint(projectId, bp.blueprint_id, {
                            approved: !bp.approved,
                          }).then(() =>
                            getManuscriptPipeline(projectId).then(
                              (r) => r.success && r.data && setPipeline(r.data)
                            )
                          )
                        }
                        className={`text-xs rounded px-2 py-0.5 border ${
                          bp.approved
                            ? "border-green-600 text-green-400"
                            : "border-surface-border text-ink-muted hover:border-green-600 hover:text-green-400"
                        }`}
                      >
                        {bp.approved ? "✓ Approved" : "Approve"}
                      </button>
                    </div>
                  </>
                )}
              </div>
            );
          })}
          <button
            onClick={handleApproveBlueprints}
            disabled={loading}
            className="self-end flex items-center gap-2 px-4 py-2 bg-ink text-white rounded text-sm font-medium disabled:opacity-40"
          >
            {loading && <Spinner />}
            Approve All → Plan Visuals
          </button>
        </div>
      )}

      {/* ── Stage 4: Visuals ── */}
      {(si === 4) && pipeline && (
        <div className="flex flex-col gap-3">
          <StageHeader stage={4} current={si} label="Review Visual Prompts" />
          <p className="text-xs text-ink-muted">
            Edit image/video prompts before generation. Toggle between image slideshow and direct
            video generation per scene.
          </p>
          {pipeline.scene_visuals.map((sv) => {
            const bp = pipeline.blueprints.find((b) => b.blueprint_id === sv.blueprint_id);
            return (
              <div
                key={sv.visuals_id}
                className="border border-surface-border rounded-lg p-3 flex flex-col gap-2 bg-surface-100"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-ink">
                    {bp?.scene_title ?? "Scene"}
                  </p>
                  <button
                    onClick={() => handleToggleApproach(sv)}
                    disabled={loadingItemId === sv.visuals_id}
                    className={`text-[10px] rounded px-2 py-0.5 font-medium border transition-colors ${
                      sv.visual_approach === "images"
                        ? "border-blue-700 text-blue-300 hover:border-purple-700 hover:text-purple-300"
                        : "border-purple-700 text-purple-300 hover:border-blue-700 hover:text-blue-300"
                    }`}
                  >
                    {loadingItemId === sv.visuals_id ? (
                      <Spinner />
                    ) : sv.visual_approach === "images" ? (
                      "Images → switch to Video"
                    ) : (
                      "Video → switch to Images"
                    )}
                  </button>
                </div>

                {sv.visual_approach === "images" ? (
                  <div className="flex flex-col gap-1.5">
                    {sv.image_assets.sort((a, b) => a.order - b.order).map((asset) => (
                      <div key={asset.asset_id} className="flex flex-col gap-1">
                        <label className="text-[10px] text-ink-muted">
                          Image {asset.order + 1} ({asset.display_duration}s)
                        </label>
                        <EditableText
                          value={visualEdits[asset.asset_id] ?? asset.prompt}
                          onChange={(v) =>
                            setVisualEdits((p) => ({ ...p, [asset.asset_id]: v }))
                          }
                          multiline
                          placeholder="Image prompt for DALL-E…"
                          className="text-xs"
                        />
                      </div>
                    ))}
                    <button
                      onClick={() => handleSaveVisualPrompt(sv)}
                      disabled={loadingItemId === sv.visuals_id}
                      className="self-end flex items-center gap-1 text-xs px-2 py-0.5 bg-surface-hover border border-surface-border rounded hover:border-ink-muted"
                    >
                      {loadingItemId === sv.visuals_id && <Spinner />}
                      Save Prompts
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] text-ink-muted">Video generation prompt</label>
                    <EditableText
                      value={
                        visualEdits[sv.video_asset?.asset_id ?? ""] ??
                        sv.video_asset?.prompt ??
                        ""
                      }
                      onChange={(v) => {
                        if (sv.video_asset)
                          setVisualEdits((p) => ({
                            ...p,
                            [sv.video_asset!.asset_id]: v,
                          }));
                      }}
                      multiline
                      placeholder="Text-to-video prompt…"
                    />
                    <button
                      onClick={async () => {
                        if (!sv.video_asset) return;
                        setLoadingItemId(sv.visuals_id);
                        await patchVisuals(projectId, sv.visuals_id, {
                          video_asset: {
                            prompt: visualEdits[sv.video_asset.asset_id] ?? sv.video_asset.prompt,
                          },
                        });
                        const pl = await getManuscriptPipeline(projectId);
                        if (pl.success && pl.data) setPipeline(pl.data);
                        setLoadingItemId(null);
                      }}
                      disabled={loadingItemId === sv.visuals_id}
                      className="self-end flex items-center gap-1 text-xs px-2 py-0.5 bg-surface-hover border border-surface-border rounded hover:border-ink-muted"
                    >
                      {loadingItemId === sv.visuals_id && <Spinner />}
                      Save Prompt
                    </button>
                  </div>
                )}

                <div className="flex gap-2 justify-end">
                  <button
                    onClick={() => handleRegenVisuals(sv)}
                    disabled={loadingItemId === sv.visuals_id}
                    className="flex items-center gap-1 text-xs text-ink-muted hover:text-ink border border-surface-border rounded px-2 py-0.5"
                  >
                    {loadingItemId === sv.visuals_id ? <Spinner /> : "↺"}
                    Re-roll All Prompts
                  </button>
                  <button
                    onClick={() =>
                      patchVisuals(projectId, sv.visuals_id, { approved: !sv.approved }).then(() =>
                        getManuscriptPipeline(projectId).then(
                          (r) => r.success && r.data && setPipeline(r.data)
                        )
                      )
                    }
                    className={`text-xs rounded px-2 py-0.5 border ${
                      sv.approved
                        ? "border-green-600 text-green-400"
                        : "border-surface-border text-ink-muted hover:border-green-600 hover:text-green-400"
                    }`}
                  >
                    {sv.approved ? "✓ Approved" : "Approve"}
                  </button>
                </div>
              </div>
            );
          })}
          <button
            onClick={handleApproveVisuals}
            disabled={loading}
            className="self-end flex items-center gap-2 px-4 py-2 bg-ink text-white rounded text-sm font-medium disabled:opacity-40"
          >
            {loading && <Spinner />}
            Approve Visuals
          </button>
        </div>
      )}

      {/* ── Stage between visuals approved and finalize ── */}
      {pipeline?.status === "generating" && (
        <div className="flex flex-col items-center gap-3 py-6">
          <p className="text-sm text-ink font-medium">Ready to build timeline</p>
          <p className="text-xs text-ink-muted text-center">
            All stages approved. Click below to convert the pipeline into a fully editable
            video timeline.
          </p>
          <button
            onClick={handleFinalize}
            disabled={loading}
            className="flex items-center gap-2 px-6 py-2.5 bg-green-700 hover:bg-green-600 text-white rounded-lg text-sm font-semibold transition-colors disabled:opacity-40"
          >
            {loading && <Spinner />}
            Build Timeline & Open Editor
          </button>
        </div>
      )}

      {/* ── Stage 5: Complete ── */}
      {pipeline?.status === "complete" && (
        <div className="flex flex-col items-center gap-3 py-6">
          <div className="w-10 h-10 rounded-full bg-green-600 flex items-center justify-center text-white text-lg">
            ✓
          </div>
          <p className="text-sm font-semibold text-ink">Pipeline complete!</p>
          <p className="text-xs text-ink-muted text-center">
            Your manuscript has been converted to a video timeline.
            Use the standard editor on the right to refine further.
          </p>
        </div>
      )}
    </div>
  );
}
