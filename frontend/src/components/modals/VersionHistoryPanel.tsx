"use client";
import type { TimelineVersion } from "@/lib/types";

interface VersionHistoryPanelProps {
  versions: TimelineVersion[];
  currentVersion: number;
  onRestore: (version: number) => void;
  onClose: () => void;
}

function formatTimestamp(ts: string) {
  try {
    return new Date(ts).toLocaleString(undefined, {
      month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
    });
  } catch { return ts; }
}

export default function VersionHistoryPanel({ versions, currentVersion, onRestore, onClose }: VersionHistoryPanelProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-end">
      <div className="absolute inset-0 bg-ink/20 backdrop-blur-[2px]" onClick={onClose} />
      <div className="relative w-80 h-full bg-white border-l border-surface-border shadow-2xl flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-surface-border">
          <h2 className="text-base font-bold text-ink">Version History</h2>
          <button onClick={onClose} className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-stone-100 text-ink-secondary transition-colors">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* List */}
        <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-2">
          {versions.length === 0 && (
            <div className="text-center py-12 text-ink-muted text-sm">No history yet</div>
          )}
          {[...versions].reverse().map((v) => {
            const isCurrent = v.version === currentVersion;
            return (
              <div
                key={v.version}
                className={`p-3 rounded-xl border transition-all ${
                  isCurrent
                    ? "bg-white border-ink shadow-card ring-1 ring-ink/20"
                    : "bg-white border-surface-border hover:border-stone-300 shadow-sm"
                }`}
              >
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-ink">v{v.version}</span>
                    {isCurrent && (
                      <span className="text-xs bg-ink text-white rounded-md px-1.5 py-0.5 font-medium">Current</span>
                    )}
                  </div>
                  <span className="text-xs text-ink-muted tabular-nums">{formatTimestamp(v.created_at ?? v.timestamp)}</span>
                </div>
                {v.description && (
                  <p className="text-xs text-ink-secondary leading-relaxed mb-2">{v.description}</p>
                )}
                {!isCurrent && (
                  <button
                    onClick={() => onRestore(v.version)}
                    className="w-full text-xs font-medium text-ink-secondary hover:text-ink border border-surface-border
                               rounded-lg py-1.5 hover:bg-stone-50 transition-colors"
                  >
                    Restore this version
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
