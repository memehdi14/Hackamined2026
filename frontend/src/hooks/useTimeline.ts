import { useState, useCallback } from "react";
import type { Timeline } from "@/lib/types";
import { getTimeline, applyCommands, undoTimeline } from "@/lib/api";

export function useTimeline(projectId: string | null) {
  const [timeline, setTimeline] = useState<Timeline | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTimeline = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await getTimeline(projectId);
      if (res.success && res.data) setTimeline(res.data);
      else setError(res.error ?? "Failed to load timeline");
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const apply = useCallback(async (batchId: string): Promise<{ ok: boolean; error?: string }> => {
    if (!projectId) return { ok: false, error: "No project" };
    setLoading(true);
    try {
      const res = await applyCommands(projectId, batchId);
      if (res.success) {
        await fetchTimeline();
        return { ok: true };
      } else {
        const msg = res.error ?? "Failed to apply commands";
        setError(msg);
        return { ok: false, error: msg };
      }
    } catch (e: unknown) {
      const msg = (e as Error).message;
      setError(msg);
      return { ok: false, error: msg };
    } finally {
      setLoading(false);
    }
  }, [projectId, fetchTimeline]);

  const undo = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const res = await undoTimeline(projectId);
      if (res.success) {
        // Backend returns TimelineApplyResponse; reload full timeline.
        await fetchTimeline();
      } else {
        setError(res.error ?? "Undo failed");
      }
    } catch (e: unknown) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [projectId, fetchTimeline]);

  return { timeline, loading, error, fetchTimeline, apply, undo, setTimeline };
}
