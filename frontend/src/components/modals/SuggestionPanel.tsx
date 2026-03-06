"use client";
import type { CommandBatch, EditCommand } from "@/lib/types";
import ConfidenceBar from "@/components/shared/ConfidenceBar";

interface SuggestionPanelProps {
  batch: CommandBatch | null;
  onApprove: (batchId: string) => void;
  onReject: (batchId: string) => void;
  isApplying?: boolean;
}

const ACTION_LABELS: Record<string, string> = {
  add_scene: "Add scene",
  delete_scene: "Delete scene",
  update_narration: "Update narration script",
  add_text: "Add text overlay",
  delete_text: "Delete text overlay",
  replace_text: "Replace text content",
  move_text: "Move text position",
  style_text: "Style text",
  replace_image: "Replace image",
  add_image: "Add image overlay",
  delete_image: "Delete image",
  resize_image: "Resize image",
  replace_audio: "Replace audio",
  add_audio: "Add audio track",
  delete_audio: "Delete audio track",
  set_audio_volume: "Set audio volume",
  trim: "Trim clip",
  set_clip_volume: "Set clip volume",
  mute_clip: "Mute / unmute clip",
  trim_silence: "Trim silence",
  add_zoom: "Add zoom effect",
  add_filter: "Add visual filter",
  add_transition: "Add transition",
  replace_element: "Replace detected element",
};

const ACTION_ICONS: Record<string, string> = {
  add_text: "Aa", style_text: "Aa", replace_text: "Aa", move_text: "Aa", delete_text: "Aa",
  add_image: "🖼", replace_image: "🖼", delete_image: "🖼", resize_image: "🖼",
  add_audio: "♪", replace_audio: "♪", delete_audio: "♪", set_audio_volume: "♪",
  trim: "✂", set_clip_volume: "🔊", mute_clip: "🔇", trim_silence: "✂",
  add_zoom: "🔍", add_filter: "FX", add_transition: "⇄",
  add_scene: "+", delete_scene: "−", update_narration: "📝",
  replace_element: "🔄",
};

/** Build a short human-readable summary of what the command does */
function describeCommand(cmd: EditCommand): string | null {
  const p = cmd.parameters as Record<string, unknown>;
  switch (cmd.command_type) {
    case "add_text": return p.content ? `"${String(p.content).slice(0, 50)}"` : null;
    case "replace_element": {
      const nc = p.new_content ? String(p.new_content).slice(0, 40) : null;
      const rt = p.replacement_type ? String(p.replacement_type) : null;
      return [rt, nc ? `→ "${nc}"` : null].filter(Boolean).join(": ") || "Replace detected content";
    }
    case "replace_text": return p.new_content ? `→ "${String(p.new_content).slice(0, 50)}"` : null;
    case "style_text": {
      const s = p.style as Record<string, unknown> | undefined;
      if (!s) return null;
      const parts: string[] = [];
      if (s.font_family) parts.push(String(s.font_family));
      if (s.font_size) parts.push(`${s.font_size}px`);
      if (s.color) parts.push(String(s.color));
      return parts.join(", ") || null;
    }
    case "move_text": {
      const pos = p.position as Record<string, unknown> | undefined;
      return pos ? `to (${pos.x}, ${pos.y})` : null;
    }
    case "trim": {
      const s = p.new_source_start, e = p.new_source_end;
      return s != null || e != null ? `${s ?? "?"}s – ${e ?? "?"}s` : null;
    }
    case "set_clip_volume":
    case "set_audio_volume":
      return p.volume != null ? `${Math.round(Number(p.volume) * 100)}%` : null;
    case "add_filter": return p.filter_type ? String(p.filter_type) : null;
    case "add_zoom": return p.direction ? `zoom ${p.direction}` : null;
    case "add_transition": return p.transition_type ? `${p.transition_type} (${p.duration ?? 0.5}s)` : null;
    case "update_narration": return p.narration ? `"${String(p.narration).slice(0, 50)}…"` : null;
    default: return null;
  }
}

function CommandRow({ cmd, index }: { cmd: EditCommand; index: number }) {
  const icon = ACTION_ICONS[cmd.command_type] ?? "•";
  const detail = describeCommand(cmd);

  return (
    <div className="flex items-start gap-3 p-3 rounded-xl bg-stone-50 border border-surface-border">
      <span className="w-6 h-6 flex items-center justify-center rounded-full bg-stone-200 text-xs font-bold text-stone-600 shrink-0 mt-0.5">
        {icon}
      </span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2 mb-1">
          <p className="text-sm font-semibold text-ink">{ACTION_LABELS[cmd.command_type] ?? cmd.command_type}</p>
          {cmd.confidence != null && (
            <span className="text-xs text-ink-secondary tabular-nums shrink-0">{Math.round(cmd.confidence * 100)}%</span>
          )}
        </div>
        {/* Human-readable detail of what the command does */}
        {detail && (
          <p className="text-xs text-stone-600 mb-1 truncate">{detail}</p>
        )}
        {cmd.confidence != null && (
          <ConfidenceBar value={cmd.confidence} />
        )}
        {/* Warning for low confidence */}
        {cmd.confidence != null && cmd.confidence < 0.6 && (
          <div className="flex items-center gap-1.5 mt-2 text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-2 py-1">
            <svg className="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            Low confidence — review carefully
          </div>
        )}
      </div>
    </div>
  );
}

export default function SuggestionPanel({ batch, onApprove, onReject, isApplying }: SuggestionPanelProps) {
  if (!batch) return null;

  const avgConfidence = batch.commands.length > 0
    ? batch.commands.reduce((s, c) => s + (c.confidence ?? 0.8), 0) / batch.commands.length
    : 0;

  return (
    /* Backdrop */
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-4">
      <div className="absolute inset-0 bg-ink/20 backdrop-blur-[2px]" onClick={() => onReject(batch.batch_id)} />
      <div className="relative w-full max-w-md bg-white rounded-2xl shadow-2xl border border-surface-border overflow-hidden">
        {/* Header */}
        <div className="px-5 pt-5 pb-4 border-b border-surface-border">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-ink">Review AI Suggestions</h2>
              <p className="text-xs text-ink-secondary mt-0.5">
                {batch.commands.length} edit{batch.commands.length !== 1 ? "s" : ""} queued
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs font-medium text-ink-secondary mb-1">Overall Confidence</p>
              <ConfidenceBar value={avgConfidence} showLabel />
            </div>
          </div>
          {batch.source_reference && (
            <p className="text-xs text-ink-muted mt-2 italic">"{batch.source_reference}"</p>
          )}
        </div>

        {/* Command list */}
        <div className="p-4 flex flex-col gap-3 max-h-72 overflow-y-auto">
          {batch.commands.map((cmd, i) => (
            <CommandRow key={cmd.command_id} cmd={cmd} index={i} />
          ))}
        </div>

        {/* Footer actions */}
        <div className="px-5 pb-5 pt-3 border-t border-surface-border flex items-center gap-3">
          <button
            onClick={() => onReject(batch.batch_id)}
            disabled={isApplying}
            className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl border border-stone-300
                       text-sm font-semibold text-ink-secondary hover:bg-stone-50 hover:text-ink
                       disabled:opacity-50 transition-colors"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
            Reject
          </button>
          <button
            onClick={() => onApprove(batch.batch_id)}
            disabled={isApplying}
            className="flex-1 btn-approve flex items-center justify-center gap-2"
          >
            {isApplying ? (
              <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
            ) : (
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            )}
            {isApplying ? "Applying…" : "Approve All"}
          </button>
        </div>
      </div>
    </div>
  );
}
