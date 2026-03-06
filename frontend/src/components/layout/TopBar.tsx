"use client";

interface TopBarProps {
  projectName: string;
  version?: number;
  onExport: () => void;
  onUndo: () => void;
  onSettings: () => void;
  onHistory?: () => void;
  onBack: () => void;
  isExporting?: boolean;
  exportProgress?: number;
  downloadUrl?: string | null;
  onDownload?: () => void;
  renderError?: string | null;
}

export default function TopBar({
  projectName, version, onExport, onUndo, onSettings, onHistory, onBack,
  isExporting, exportProgress, downloadUrl, onDownload, renderError,
}: TopBarProps) {
  return (
    <header className="h-14 bg-white border-b border-surface-border flex items-center px-5 gap-4 z-20 shadow-top shrink-0">
      {/* Left */}
      <button
        onClick={onBack}
        className="flex items-center gap-1.5 text-sm text-ink-secondary hover:text-ink transition-colors font-medium"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Back
      </button>

      <div className="w-px h-5 bg-surface-border" />

      {/* Project name */}
      <div className="flex flex-col justify-center">
        <span className="text-sm font-semibold text-ink leading-tight truncate max-w-[240px]">
          {projectName}
        </span>
        <span className="text-xs text-ink-muted leading-tight">Video Editor</span>
      </div>

      {/* Logo */}
      <div className="ml-1 flex items-center gap-1">
        <div className="w-5 h-5 rounded bg-gradient-to-br from-violet-500 to-cyan-400 flex items-center justify-center">
          <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}><path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.069A1 1 0 0121 8.87v6.26a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg>
        </div>
        <span className="text-xs font-black tracking-tight text-ink">Story<span className="text-violet-600">Hack</span></span>
      </div>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Export progress bar */}
      {isExporting && exportProgress != null && (
        <div className="flex items-center gap-2 text-xs text-ink-secondary font-medium">
          <div className="w-32 h-1.5 bg-stone-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-ink rounded-full transition-all duration-500"
              style={{ width: `${exportProgress}%` }}
            />
          </div>
          <span>{exportProgress}%</span>
        </div>
      )}

      {/* Version */}
      {version != null && (
        <span className="text-xs text-ink-muted font-medium tabular-nums">
          v{version}
        </span>
      )}

      {/* Undo */}
      <button
        onClick={onUndo}
        title="Undo last change"
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-ink-secondary hover:text-ink hover:bg-surface-hover rounded-lg transition-colors font-medium"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6" />
        </svg>
        Undo
      </button>

      {/* History */}
      {onHistory && (
        <button
          onClick={onHistory}
          title="Version history"
          className="p-2 text-ink-secondary hover:text-ink hover:bg-surface-hover rounded-lg transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </button>
      )}

      {/* Settings */}
      <button
        onClick={onSettings}
        className="p-2 text-ink-secondary hover:text-ink hover:bg-surface-hover rounded-lg transition-colors"
        title="Settings"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round"
            d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
      </button>

      {/* Render error */}
      {renderError && (
        <span className="text-xs text-red-500 font-medium max-w-[200px] truncate" title={renderError}>
          Export failed
        </span>
      )}

      {/* Download button — shown when export is ready */}
      {downloadUrl && !isExporting && (
        <button
          onClick={onDownload}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-700 text-white text-sm font-semibold rounded-lg
                     hover:bg-emerald-800 transition-all duration-150 shadow-sm"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          Download
        </button>
      )}

      {/* Export */}
      <button
        onClick={onExport}
        disabled={isExporting}
        className="flex items-center gap-2 px-4 py-2 bg-stone-900 text-white text-sm font-semibold rounded-lg
                   hover:bg-black disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-150 shadow-sm"
      >
        {isExporting ? (
          <>
            <div className="w-3.5 h-3.5 border-2 border-white/40 border-t-white rounded-full animate-spin" />
            Rendering…
          </>
        ) : (
          <>
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            Export Video
          </>
        )}
      </button>
    </header>
  );
}
