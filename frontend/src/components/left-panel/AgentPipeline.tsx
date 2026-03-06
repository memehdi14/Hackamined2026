import type { PipelineStage } from "@/lib/types";

interface AgentPipelineProps {
  activeStage: PipelineStage;
}

const stages: { id: PipelineStage; label: string; sub: string; icon: React.ReactNode }[] = [
  {
    id: "plan",
    label: "Plan",
    sub: "Analyze document structure",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
      </svg>
    ),
  },
  {
    id: "draft",
    label: "Draft",
    sub: "Generate script & visuals",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
      </svg>
    ),
  },
  {
    id: "review",
    label: "Review",
    sub: "Fact-check content",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
      </svg>
    ),
  },
  {
    id: "refine",
    label: "Refine",
    sub: "Optimize scenes",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
      </svg>
    ),
  },
  {
    id: "export",
    label: "Export",
    sub: "Render final video",
    icon: (
      <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
      </svg>
    ),
  },
];

export default function AgentPipeline({ activeStage }: AgentPipelineProps) {
  const activeIdx = stages.findIndex((s) => s.id === activeStage);

  return (
    <div className="p-4 border-b border-surface-border">
      <h2 className="text-xs font-semibold text-ink-muted uppercase tracking-wider mb-4">
        AI Agent Pipeline
      </h2>

      {/* Horizontal stepper */}
      <div className="flex items-start gap-0">
        {stages.map((stage, i) => {
          const isCompleted = i < activeIdx;
          const isActive = i === activeIdx;

          return (
            <div key={stage.id} className="flex-1 flex flex-col items-center">
              <div className="flex items-center w-full">
                {/* Connector left */}
                <div className={`flex-1 h-px ${i === 0 ? "opacity-0" : isCompleted || isActive ? "bg-ink" : "bg-surface-border"}`} />

                {/* Icon circle */}
                <div className={`w-9 h-9 rounded-full flex items-center justify-center shrink-0 transition-all
                  ${isActive
                    ? "bg-ink text-white shadow-md ring-4 ring-ink/10"
                    : isCompleted
                      ? "bg-green-500 text-white"
                      : "bg-surface-hover text-ink-muted border border-surface-border"
                  }`}
                >
                  {isCompleted ? (
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  ) : (
                    <span className="w-4 h-4">{stage.icon}</span>
                  )}
                </div>

                {/* Connector right */}
                <div className={`flex-1 h-px ${i === stages.length - 1 ? "opacity-0" : isCompleted ? "bg-ink" : "bg-surface-border"}`} />
              </div>

              {/* Label */}
              <div className="mt-2 text-center px-0.5">
                <p className={`text-[10px] font-semibold leading-tight ${isActive ? "text-ink" : isCompleted ? "text-green-600" : "text-ink-muted"}`}>
                  {stage.label}
                </p>
                <p className="text-[9px] text-ink-muted leading-tight mt-0.5 hidden xl:block">
                  {stage.sub}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
