interface ThreeColumnLayoutProps {
  left: React.ReactNode;
  center: React.ReactNode;
  right: React.ReactNode;
}

export default function ThreeColumnLayout({ left, center, right }: ThreeColumnLayoutProps) {
  return (
    <div className="flex flex-1 overflow-hidden min-h-0">
      {/* Left — 280px fixed */}
      <aside className="w-[280px] shrink-0 bg-surface-DEFAULT border-r border-surface-border overflow-y-auto">
        {left}
      </aside>

      {/* Center — flex grow, overflow-hidden so inner flex column owns scrolling */}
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
