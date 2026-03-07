"use client";
import { useState } from "react";

interface ThreeColumnLayoutProps {
  left: React.ReactNode;
  center: React.ReactNode;
  right: React.ReactNode;
}

export default function ThreeColumnLayout({ left, center, right }: ThreeColumnLayoutProps) {
  const [leftExpanded, setLeftExpanded] = useState(false);
  const leftW = leftExpanded ? 480 : 280;

  return (
    <div className="flex flex-1 overflow-hidden min-h-0">
      {/* Left panel — expandable */}
      <aside
        style={{ width: leftW }}
        className="shrink-0 bg-surface-DEFAULT border-r border-surface-border flex flex-col overflow-hidden transition-[width] duration-200"
      >
        {/* Expand / collapse handle — sits at the very bottom of the aside */}
        <div className="flex-1 min-h-0 overflow-y-auto">
          {left}
        </div>
        <button
          onClick={() => setLeftExpanded((x) => !x)}
          title={leftExpanded ? "Collapse panel" : "Expand panel"}
          className="shrink-0 flex items-center justify-center gap-1.5 py-1.5 border-t border-surface-border text-ink-muted hover:text-ink hover:bg-surface-hover transition-colors text-[10px] font-medium select-none"
        >
          {leftExpanded ? (
            <>
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
              </svg>
              Collapse
            </>
          ) : (
            <>
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
              </svg>
              Expand
            </>
          )}
        </button>
      </aside>

      {/* Center — flex grow */}
      <main className="flex-1 overflow-hidden bg-surface-DEFAULT min-w-0 flex flex-col">
        {center}
      </main>

      {/* Right — 300px fixed */}
      <aside className="w-[300px] shrink-0 bg-surface-DEFAULT border-l border-surface-border overflow-y-auto">
        {right}
      </aside>
    </div>
  );
}
