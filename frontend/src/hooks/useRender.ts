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
const MAX_POLL_ATTEMPTS = 120;

export function useRender() {
  const [state, setState] = useState<RenderState>({
    taskId: null,
    status: "idle",
    outputUrl: null,
    progress: 0,
    error: null,
  });
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const inFlightRef = useRef(false);
  const attemptsRef = useRef(0);

  const stopPolling = () => {
    if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null; }
    inFlightRef.current = false;
    attemptsRef.current = 0;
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
      attemptsRef.current = 0;

      pollRef.current = setInterval(async () => {
        if (inFlightRef.current) return;
        inFlightRef.current = true;
        try {
          attemptsRef.current += 1;
          if (attemptsRef.current > MAX_POLL_ATTEMPTS) {
            stopPolling();
            setState(s => ({ ...s, status: "error", error: "Render polling timed out" }));
            return;
          }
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
        } catch {
          // Keep polling transient network failures.
        } finally {
          inFlightRef.current = false;
        }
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
