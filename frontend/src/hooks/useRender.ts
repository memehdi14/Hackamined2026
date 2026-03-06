import { useState, useCallback, useRef, useEffect } from "react";
import { exportVideo, getRenderStatus } from "@/lib/api";

interface RenderState {
  taskId: string | null;
  status: "idle" | "pending" | "processing" | "completed" | "error";
  outputUrl: string | null;
  progress: number;
  error: string | null;
}

const POLL_INTERVAL = 3000;

export function useRender() {
  const [state, setState] = useState<RenderState>({
    taskId: null,
    status: "idle",
    outputUrl: null,
    progress: 0,
    error: null,
  });
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = () => {
    if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null; }
  };

  const startRender = useCallback(async (
    projectId: string,
    options: { resolution?: string; fps?: number; format?: string } = {}
  ) => {
    stopPolling();
    setState({ taskId: null, status: "pending", outputUrl: null, progress: 0, error: null });
    try {
      const res = await exportVideo(projectId, options);
      if (!res.success || !res.data?.task_id) {
        setState(s => ({ ...s, status: "error", error: res.error ?? "Render failed to start" }));
        return;
      }
      const taskId = res.data.task_id;
      setState(s => ({ ...s, taskId, status: "processing" }));

      pollRef.current = setInterval(async () => {
        try {
          const poll = await getRenderStatus(taskId);
          if (!poll.success || !poll.data) return;
          const d = poll.data;
          setState(s => ({ ...s, progress: d.progress_percent ?? s.progress }));
          if (d.status === "complete") {
            stopPolling();
            setState(s => ({ ...s, status: "completed", outputUrl: d.export_url ?? null, progress: 100 }));
          } else if (d.status === "error") {
            stopPolling();
            setState(s => ({ ...s, status: "error", error: d.error_message ?? "Render failed" }));
          }
        } catch { /* keep polling */ }
      }, POLL_INTERVAL);
    } catch (e: unknown) {
      setState(s => ({ ...s, status: "error", error: (e as Error).message }));
    }
  }, []);

  const isRendering = state.status === "pending" || state.status === "processing";

  // Clean up polling interval on unmount
  useEffect(() => () => stopPolling(), []);

  return { ...state, isRendering, startRender };
}
