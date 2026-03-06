import type { AgentStatus } from "@/lib/types";
import StatusBadge from "@/components/shared/StatusBadge";

interface AgentStatusPanelProps {
  agents: AgentStatus[];
}

const agentIcons: Record<string, React.ReactNode> = {
  "Intent Agent": (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
    </svg>
  ),
  "Command Planner": (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
    </svg>
  ),
  "Timeline Agent": (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h8m-8 6h16" />
    </svg>
  ),
  "Preview Agent": (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
    </svg>
  ),
  "Render Agent": (
    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
    </svg>
  ),
};

const iconColors: Record<string, string> = {
  "Intent Agent":     "bg-violet-50 text-violet-600",
  "Command Planner":  "bg-blue-50 text-blue-600",
  "Timeline Agent":   "bg-orange-50 text-orange-600",
  "Preview Agent":    "bg-green-50 text-green-600",
  "Render Agent":     "bg-rose-50 text-rose-600",
};

export default function AgentStatusPanel({ agents }: AgentStatusPanelProps) {
  return (
    <div className="p-4">
      <h2 className="text-xs font-semibold text-ink-muted uppercase tracking-wider mb-3">
        AI Agents
      </h2>
      <div className="flex flex-col gap-2">
        {agents.map((agent) => (
          <div
            key={agent.name}
            className={`flex items-start gap-3 p-3 rounded-lg border transition-all duration-300 ${
              agent.status === "active"
                ? "bg-white border-stone-200 shadow-card ring-2 ring-violet-200/60 animate-pulse"
                : agent.status === "ready"
                ? "bg-green-50/50 border-green-200"
                : "bg-surface-hover border-transparent"
            }`}
          >
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 transition-all ${
              agent.status === "active" ? "scale-110" : ""
            } ${iconColors[agent.name] ?? "bg-stone-100 text-stone-600"}`}>
              {agentIcons[agent.name] ?? (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <circle cx="12" cy="12" r="9" strokeWidth={1.5} />
                </svg>
              )}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2 mb-0.5">
                <span className="text-sm font-medium text-ink truncate">{agent.name}</span>
                <StatusBadge status={agent.status} />
              </div>
              <p className="text-xs text-ink-muted leading-snug">{agent.description}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
