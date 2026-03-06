interface ConfidenceBarProps {
  value: number; // 0.0–1.0
  showLabel?: boolean;
}

export default function ConfidenceBar({ value, showLabel = true }: ConfidenceBarProps) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? "bg-green-500" : pct >= 60 ? "bg-amber-500" : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-stone-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
      </div>
      {showLabel && (
        <span className="text-xs font-medium text-ink-secondary tabular-nums w-8 text-right">{pct}%</span>
      )}
    </div>
  );
}
