export default function LoadingOverlay({ label = "Processing…" }: { label?: string }) {
  return (
    <div className="absolute inset-0 bg-white/80 backdrop-blur-sm z-10 flex flex-col items-center justify-center gap-3 rounded-xl">
      <div className="w-8 h-8 border-2 border-stone-200 border-t-ink rounded-full animate-spin" />
      <span className="text-sm text-ink-secondary font-medium">{label}</span>
    </div>
  );
}
