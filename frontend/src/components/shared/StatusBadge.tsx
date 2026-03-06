import type { AgentStatusType } from "@/lib/types";

interface StatusBadgeProps {
  status: AgentStatusType | "ready" | "draft" | "error";
  label?: string;
}

const cfg: Record<string, { dot: string; bg: string; text: string; border: string }> = {
  active: { dot: "bg-green-500", bg: "bg-green-50", text: "text-green-700", border: "border-green-200" },
  ready:  { dot: "bg-green-500", bg: "bg-green-50", text: "text-green-700", border: "border-green-200" },
  idle:   { dot: "bg-stone-400", bg: "bg-stone-50",  text: "text-stone-500", border: "border-stone-200" },
  draft:  { dot: "bg-amber-500", bg: "bg-amber-50",  text: "text-amber-700", border: "border-amber-200" },
  error:  { dot: "bg-red-500",   bg: "bg-red-50",    text: "text-red-600",   border: "border-red-200"   },
};

export default function StatusBadge({ status, label }: StatusBadgeProps) {
  const c = cfg[status] ?? cfg.idle;
  const display = label ?? status.charAt(0).toUpperCase() + status.slice(1);
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-semibold border ${c.bg} ${c.text} ${c.border}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${c.dot} ${status === "active" ? "animate-pulse" : ""}`} />
      {display}
    </span>
  );
}
