import { useState, useCallback } from "react";
import type { AgentStatus } from "@/lib/types";

const AGENT_NAMES = [
  "Intent Agent",
  "Command Planner",
  "Timeline Agent",
  "Preview Agent",
  "Render Agent",
];

const defaultStatuses = (): AgentStatus[] =>
  AGENT_NAMES.map((name) => ({ name, status: "idle" as const, description: "Waiting for input" }));

export function useAgentStatus() {
  const [agents, setAgents] = useState<AgentStatus[]>(defaultStatuses());
  const [pipelineStage, setPipelineStage] = useState<
    "idle" | "plan" | "draft" | "review" | "refine" | "export"
  >("idle");

  const setAgentStatus = useCallback((
    name: string,
    status: AgentStatus["status"],
    description?: string
  ) => {
    setAgents((prev) =>
      prev.map((a) =>
        a.name === name ? { ...a, status, description: description ?? a.description } : a
      )
    );
  }, []);

  const startProcessing = useCallback(() => {
    setPipelineStage("plan");
    setAgents((prev) =>
      prev.map((a, i) =>
        i === 0
          ? { ...a, status: "active", description: "Parsing your request…" }
          : { ...a, status: "idle", description: "Waiting…" }
      )
    );
  }, []);

  const finishProcessing = useCallback(() => {
    setPipelineStage("review");
    setAgents((prev) =>
      prev.map((a) => ({ ...a, status: "ready" as const, description: "Ready" }))
    );
  }, []);

  const resetAgents = useCallback(() => {
    setPipelineStage("idle");
    setAgents(defaultStatuses());
  }, []);

  const simulateAgentFlow = useCallback(async () => {
    const steps: Array<{ idx: number; status: AgentStatus["status"]; description: string; stage: "idle" | "plan" | "draft" | "review" | "refine" | "export" }> = [
      { idx: 0, status: "active", description: "Parsing user intent…", stage: "plan" },
      { idx: 0, status: "ready", description: "Intent parsed", stage: "plan" },
      { idx: 1, status: "active", description: "Planning edit commands…", stage: "draft" },
      { idx: 1, status: "ready", description: "Commands ready", stage: "draft" },
      { idx: 2, status: "active", description: "Applying to timeline…", stage: "refine" },
      { idx: 2, status: "ready", description: "Timeline updated", stage: "refine" },
    ];

    for (const step of steps) {
      await new Promise((r) => setTimeout(r, 600));
      setAgents((prev) =>
        prev.map((a, i) =>
          i === step.idx ? { ...a, status: step.status, description: step.description } : a
        )
      );
      setPipelineStage(step.stage);
    }
    setPipelineStage("review");
  }, []);

  return { agents, pipelineStage, setAgentStatus, startProcessing, finishProcessing, resetAgents, simulateAgentFlow };
}
