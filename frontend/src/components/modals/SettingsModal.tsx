"use client";
import { useState } from "react";

interface SettingsModalProps {
  onClose: () => void;
  onSave?: (settings: ExportSettings) => void;
}

export interface ExportSettings {
  resolution: "1920x1080" | "1280x720" | "3840x2160";
  fps: 24 | 30 | 60;
  format: "mp4" | "webm" | "mov";
}

const RESOLUTIONS: ExportSettings["resolution"][] = ["1280x720", "1920x1080", "3840x2160"];
const FPS_OPTIONS: ExportSettings["fps"][] = [24, 30, 60];
const FORMATS: ExportSettings["format"][] = ["mp4", "webm", "mov"];
const RES_LABELS: Record<string, string> = {
  "1280x720": "720p HD",
  "1920x1080": "1080p Full HD",
  "3840x2160": "4K Ultra HD",
};

export default function SettingsModal({ onClose, onSave }: SettingsModalProps) {
  const [settings, setSettings] = useState<ExportSettings>({
    resolution: "1920x1080",
    fps: 30,
    format: "mp4",
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-ink/20 backdrop-blur-[2px]" onClick={onClose} />
      <div className="relative w-full max-w-sm bg-white rounded-2xl shadow-2xl border border-surface-border overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-surface-border">
          <h2 className="text-base font-bold text-ink">Export Settings</h2>
          <button onClick={onClose} className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-stone-100 text-ink-secondary transition-colors">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="p-5 flex flex-col gap-5">
          {/* Resolution */}
          <div>
            <label className="block text-xs font-semibold text-ink-secondary uppercase tracking-wide mb-2">Resolution</label>
            <div className="flex flex-col gap-1.5">
              {RESOLUTIONS.map((r) => (
                <label key={r} className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                  settings.resolution === r ? "border-ink bg-white ring-1 ring-ink/20" : "border-surface-border bg-stone-50 hover:bg-white"
                }`}>
                  <input
                    type="radio"
                    className="accent-ink"
                    checked={settings.resolution === r}
                    onChange={() => setSettings(s => ({ ...s, resolution: r }))}
                  />
                  <div>
                    <p className="text-sm font-medium text-ink">{r}</p>
                    <p className="text-xs text-ink-secondary">{RES_LABELS[r]}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* FPS */}
          <div>
            <label className="block text-xs font-semibold text-ink-secondary uppercase tracking-wide mb-2">Frame Rate</label>
            <div className="grid grid-cols-3 gap-2">
              {FPS_OPTIONS.map((fps) => (
                <button
                  key={fps}
                  onClick={() => setSettings(s => ({ ...s, fps }))}
                  className={`py-2.5 rounded-xl border text-sm font-semibold transition-colors ${
                    settings.fps === fps
                      ? "border-ink bg-ink text-white"
                      : "border-surface-border text-ink-secondary hover:bg-stone-50"
                  }`}
                >
                  {fps}fps
                </button>
              ))}
            </div>
          </div>

          {/* Format */}
          <div>
            <label className="block text-xs font-semibold text-ink-secondary uppercase tracking-wide mb-2">Format</label>
            <div className="grid grid-cols-3 gap-2">
              {FORMATS.map((fmt) => (
                <button
                  key={fmt}
                  onClick={() => setSettings(s => ({ ...s, format: fmt }))}
                  className={`py-2.5 rounded-xl border text-sm font-semibold uppercase transition-colors ${
                    settings.format === fmt
                      ? "border-ink bg-ink text-white"
                      : "border-surface-border text-ink-secondary hover:bg-stone-50"
                  }`}
                >
                  {fmt}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-5 py-4 border-t border-surface-border flex gap-3">
          <button onClick={onClose} className="flex-1 py-2.5 rounded-xl border border-stone-300 text-sm font-semibold text-ink-secondary hover:bg-stone-50 transition-colors">
            Cancel
          </button>
          <button
            onClick={() => { onSave?.(settings); onClose(); }}
            className="flex-1 btn-primary"
          >
            Save Settings
          </button>
        </div>
      </div>
    </div>
  );
}
