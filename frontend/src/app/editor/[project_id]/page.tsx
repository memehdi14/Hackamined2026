"use client";
import { useEffect, useState, useCallback, useMemo, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import type { Scene, CommandBatch } from "@/lib/types";
import type { ExportSettings } from "@/components/modals/SettingsModal";

import ThreeColumnLayout from "@/components/layout/ThreeColumnLayout";
import TopBar from "@/components/layout/TopBar";

import AgentStatusPanel from "@/components/left-panel/AgentStatusPanel";
import AgentPipeline from "@/components/left-panel/AgentPipeline";
import ManuscriptPipelinePanel from "@/components/left-panel/ManuscriptPipelinePanel";

import VideoPlayer from "@/components/center-panel/VideoPlayer";
import type { VideoPlayerHandle } from "@/components/center-panel/VideoPlayer";
import TabBar, { type Tab } from "@/components/center-panel/TabBar";
import ScriptTab from "@/components/center-panel/ScriptTab";
import VisualsTab from "@/components/center-panel/VisualsTab";
import AudioTab from "@/components/center-panel/AudioTab";
import ChatInput from "@/components/center-panel/ChatInput";

import SceneTimeline from "@/components/right-panel/SceneTimeline";

import SuggestionPanel from "@/components/modals/SuggestionPanel";
import SettingsModal from "@/components/modals/SettingsModal";
import VersionHistoryPanel from "@/components/modals/VersionHistoryPanel";

import { useTimeline } from "@/hooks/useTimeline";
import { useAgentStatus } from "@/hooks/useAgentStatus";
import { usePreview } from "@/hooks/usePreview";
import { useRender } from "@/hooks/useRender";

import { submitIntent, getProcessingStatus } from "@/lib/api";

export default function EditorPage() {
  const params = useParams();
  const router = useRouter();
  const projectId = params?.project_id as string | null;

  const { timeline, loading: tlLoading, error: tlError, fetchTimeline, apply, undo } = useTimeline(projectId);
  const { agents, pipelineStage, startProcessing, finishProcessing, simulateAgentFlow } = useAgentStatus();
  const preview = usePreview();
  const render = useRender();

  const [selectedSceneId, setSelectedSceneId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("script");
  const [pendingBatch, setPendingBatch] = useState<CommandBatch | null>(null);
  const [isApplying, setIsApplying] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [clarification, setClarification] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [leftMode, setLeftMode] = useState<"agents" | "manuscript">("agents");
  const [exportSettings, setExportSettings] = useState<ExportSettings>({ resolution: "1920x1080", fps: 30, format: "mp4" });
  const [autoProcessStatus, setAutoProcessStatus] = useState<"processing" | "done" | "error" | "idle">("idle");
  const [autoProcessMsg, setAutoProcessMsg] = useState("");
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const videoPlayerRef = useRef<VideoPlayerHandle>(null);
  // Removed isScrolled state — was causing infinite re-render scroll crash

  // Chat message history
  type ChatMsg = { role: "user" | "ai" | "error"; text: string };
  const [chatMessages, setChatMessages] = useState<ChatMsg[]>([]);
  const chatEndRef = useRef<HTMLDivElement>(null);

  /* Auto-poll processing status until done, then refresh timeline */
  const startPolling = useCallback((forceProcessing = false) => {
    if (!projectId) return;
    // Clear any existing poll
    if (pollRef.current) clearInterval(pollRef.current);
    let attempts = 0;
    let idleCount = 0;
    let inFlight = false;
    let timelineRefreshTick = 0;
    const MAX = 120; // 4 min @ 2s
    // Only show spinner immediately if caller knows we're processing
    if (forceProcessing) setAutoProcessStatus("processing");

    const tick = async () => {
      if (inFlight) return;
      inFlight = true;
      attempts++;
      if (attempts > MAX) {
        clearInterval(pollRef.current!);
        setAutoProcessStatus("done");
        inFlight = false;
        return;
      }
      try {
        const res = await getProcessingStatus(projectId).catch(() => null);
        const s = res?.data?.status ?? "idle";
        const m = res?.data?.message ?? "";
        setAutoProcessStatus(s as typeof autoProcessStatus);
        setAutoProcessMsg(m);

        if (s === "processing") {
          timelineRefreshTick += 1;
          // Refresh timeline occasionally while processing (every ~6s).
          if (timelineRefreshTick >= 3) {
            timelineRefreshTick = 0;
            fetchTimeline();
          }
        } else {
          timelineRefreshTick = 0;
        }

        if (s === "done" || s === "error") {
          clearInterval(pollRef.current!);
          if (s === "done") {
            fetchTimeline();
            // If message mentions PDF, auto-switch to manuscript panel
            if (m.toLowerCase().includes("pdf") || m.toLowerCase().includes("sections")) {
              setLeftMode("manuscript");
            }
          }
        }

        // Stop polling if backend says idle for 3 consecutive checks
        if (s === "idle") { idleCount++; if (idleCount >= 3) clearInterval(pollRef.current!); }
        else { idleCount = 0; }
      } finally {
        inFlight = false;
      }
    };
    // Check immediately, then every 2s
    tick();
    pollRef.current = setInterval(tick, 2000);
  }, [projectId, fetchTimeline]);

  useEffect(() => {
    startPolling();
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  /* Load timeline on mount */
  useEffect(() => {
    if (projectId) fetchTimeline();
  }, [projectId, fetchTimeline]);

  /* Auto-scroll chat */
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages]);

  /* Auto-select first scene */
  useEffect(() => {
    if (timeline && timeline.scenes.length > 0 && !selectedSceneId) {
      setSelectedSceneId(timeline.scenes[0].scene_id);
    }
  }, [timeline, selectedSceneId]);

  /* Keyboard shortcuts */
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      const isInput = tag === "INPUT" || tag === "TEXTAREA" || (e.target as HTMLElement)?.isContentEditable;

      // Space → toggle play/pause (only when not typing)
      if (e.code === "Space" && !isInput) {
        e.preventDefault();
        videoPlayerRef.current?.togglePlay();
      }
      // Ctrl+Z → undo
      if ((e.ctrlKey || e.metaKey) && e.key === "z" && !e.shiftKey) {
        e.preventDefault();
        undo();
      }
      // Ctrl+Shift+E → export
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === "E") {
        e.preventDefault();
        handleExport();
      }
      // Left/Right arrows → navigate scenes (only when not typing)
      if (!isInput && timeline && timeline.scenes.length > 0) {
        const idx = timeline.scenes.findIndex((s) => s.scene_id === selectedSceneId);
        if (e.key === "ArrowLeft" && idx > 0) {
          e.preventDefault();
          setSelectedSceneId(timeline.scenes[idx - 1].scene_id);
        }
        if (e.key === "ArrowRight" && idx < timeline.scenes.length - 1) {
          e.preventDefault();
          setSelectedSceneId(timeline.scenes[idx + 1].scene_id);
        }
      }
      // Escape → close modals
      if (e.key === "Escape") {
        if (showSettings) setShowSettings(false);
        if (showHistory) setShowHistory(false);
        if (pendingBatch) setPendingBatch(null);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [undo, timeline, selectedSceneId, showSettings, showHistory, pendingBatch]);

  const selectedScene: Scene | null =
    timeline?.scenes.find((s) => s.scene_id === selectedSceneId) ?? null;

  const totalDuration = timeline?.scenes.reduce((s, sc) => s + (sc.duration ?? 0), 0) ?? 0;

  // Derive a browser-accessible URL for the raw uploaded source file
  const sourceVideoUrl = useMemo(() => {
    if (!timeline?.source_document) return null;
    const normalized = timeline.source_document.replace(/\\/g, "/");
    const idx = normalized.toLowerCase().indexOf("/uploads/");
    if (idx === -1) return null;
    const rel = normalized.slice(idx); // e.g. /uploads/project-id/file.mp4
    return encodeURI(rel);
  }, [timeline]);

  /* Chat submit → intent → suggestion panel */
  const handleChat = useCallback(async (message: string) => {
    if (!projectId) return;
    setChatMessages((prev) => [...prev, { role: "user", text: message }]);
    setIsProcessing(true);
    startProcessing();
    void simulateAgentFlow();
    try {
      const res = await submitIntent(projectId, message, chatMessages.slice(-10));
      finishProcessing();
      if (res.success && res.data?.command_batch && res.data.command_batch.commands?.length > 0) {
        setClarification(null);
        setPendingBatch(res.data.command_batch);
        const desc = res.data.command_batch.description || `${res.data.command_batch.commands.length} edit(s) ready`;
        setChatMessages((prev) => [...prev, { role: "ai", text: `${desc} — Review the suggestion panel to approve.` }]);
      } else if (res.success && res.data?.is_ambiguous && res.data?.clarification_question) {
        setClarification(res.data.clarification_question);
        setChatMessages((prev) => [...prev, { role: "ai", text: res.data!.clarification_question! }]);
      } else if (res.success && res.data?.command_batch && res.data.command_batch.commands?.length === 0) {
        const desc = res.data.command_batch.description || "No matching elements found for that edit.";
        setChatMessages((prev) => [...prev, { role: "ai", text: desc }]);
      } else if (!res.success) {
        setChatMessages((prev) => [...prev, { role: "error", text: res.error || "Something went wrong." }]);
      }
    } catch (e: unknown) {
      finishProcessing();
      setChatMessages((prev) => [...prev, { role: "error", text: (e as Error).message || "Request failed." }]);
    } finally {
      setIsProcessing(false);
    }
  }, [projectId, startProcessing, finishProcessing, simulateAgentFlow, chatMessages]);

  /* Approve suggestion → apply to timeline, then auto-navigate to see changes */
  const handleApprove = useCallback(async (batchId: string) => {
    // Capture batch info before clearing it
    const batch = pendingBatch;
    setIsApplying(true);
    const result = await apply(batchId);
    if (result?.ok) {
      setPendingBatch(null);
      setChatMessages((prev) => [...prev, { role: "ai", text: "Changes applied to timeline." }]);

      // Auto-navigate: switch to the tab that shows the applied edit
      if (batch?.commands?.length) {
        const cmd = batch.commands[0];
        const type = cmd.command_type;
        // Pick the right tab
        const textCmds = new Set(["add_text", "delete_text", "replace_text", "move_text", "style_text", "update_narration"]);
        const visualCmds = new Set(["add_image", "delete_image", "resize_image", "replace_image", "add_zoom", "add_filter", "add_transition"]);
        const audioCmds = new Set(["add_audio", "delete_audio", "mute_clip", "set_clip_volume", "set_audio_volume", "replace_audio"]);
        if (textCmds.has(type)) setActiveTab("script");
        else if (visualCmds.has(type)) setActiveTab("visuals");
        else if (audioCmds.has(type)) setActiveTab("audio");

        // Auto-select affected scene
        if (cmd.target_id && cmd.target_type === "scene") {
          setSelectedSceneId(cmd.target_id);
        }
      }
    } else {
      setPendingBatch(null);
      setChatMessages((prev) => [...prev, { role: "error", text: result?.error || "Failed to apply changes." }]);
    }
    setIsApplying(false);
  }, [apply, pendingBatch]);

  /* Reject */
  const handleReject = useCallback((_batchId: string) => {
    setPendingBatch(null);
    setChatMessages((prev) => [...prev, { role: "ai", text: "Edits rejected." }]);
  }, []);

  /* Preview */
  const handlePreview = () => {
    if (projectId) preview.startPreview(projectId, selectedSceneId ?? undefined);
  };

  /* Export */
  const handleExport = () => {
    if (projectId) {
      render.startRender(projectId, {
        resolution: exportSettings.resolution,
        fps: exportSettings.fps,
        format: exportSettings.format,
      });
    }
  };

  /* Download exported video */
  const handleDownload = () => {
    if (render.outputUrl) {
      const a = document.createElement("a");
      a.href = render.outputUrl;
      a.download = `${(timeline?.project_name ?? "storyhack_export").replace(/[^a-zA-Z0-9_-]/g, "_")}.${exportSettings.format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  };

  /* Auto-download when render done */
  useEffect(() => {
    if (render.status === "completed" && render.outputUrl) {
      handleDownload();
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [render.status, render.outputUrl]);

  /* ── Layout sections ── */

  const leftPanel = (
    <div className="h-full flex flex-col bg-surface-DEFAULT border-r border-surface-border">
      {/* Mode tabs */}
      <div className="flex border-b border-surface-border shrink-0">
        <button
          onClick={() => setLeftMode("manuscript")}
          className={`flex-1 py-2.5 text-xs font-semibold transition-colors ${
            leftMode === "manuscript"
              ? "text-ink border-b-2 border-ink bg-surface-hover"
              : "text-ink-muted hover:text-ink"
          }`}
        >
          <svg className="w-3.5 h-3.5 inline -mt-px mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
          Manuscript
        </button>
        <button
          onClick={() => setLeftMode("agents")}
          className={`flex-1 py-2.5 text-xs font-semibold transition-colors ${
            leftMode === "agents"
              ? "text-ink border-b-2 border-ink bg-surface-hover"
              : "text-ink-muted hover:text-ink"
          }`}
        >
          <svg className="w-3.5 h-3.5 inline -mt-px mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>
          Agents
        </button>
      </div>

      {/* Manuscript pipeline */}
      {leftMode === "manuscript" && projectId && (
        <div className="flex-1 min-h-0 overflow-y-auto">
          <ManuscriptPipelinePanel projectId={projectId} onFinalize={() => {
            fetchTimeline();
            // Restart polling — finalize triggers background video generation
            startPolling(true);
          }} />
        </div>
      )}

      {/* Agent pipeline & status */}
      {leftMode === "agents" && (
        <>
          <div className="p-4 border-b border-surface-border">
            <h2 className="text-xs font-semibold text-ink-secondary uppercase tracking-wide mb-3">Agent Pipeline</h2>
            <AgentPipeline activeStage={pipelineStage} />
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <h2 className="text-xs font-semibold text-ink-secondary uppercase tracking-wide mb-3">Agents</h2>
            <AgentStatusPanel agents={agents} />
          </div>
          {timeline && (
            <div className="p-4 border-t border-surface-border text-xs text-ink-secondary">
              <p>Version <span className="font-semibold text-ink">v{timeline.version}</span></p>
              <p>{timeline.scenes.length} scenes · {Math.round(totalDuration)}s total</p>
            </div>
          )}
        </>
      )}
    </div>
  );

  const centerPanel = (
    <div className="flex-1 min-h-0 flex flex-col bg-stone-50 overflow-hidden relative">
      {/* 1. Video Player — dark header strip */}
      <div className="shrink-0 z-20 bg-stone-950 px-4 py-3">
        <VideoPlayer
          ref={videoPlayerRef}
          previewUrl={preview.previewUrl ?? sourceVideoUrl}
          scene={selectedScene}
          sceneLabel={selectedScene?.label}
          isGenerating={preview.isGenerating}
          progress={preview.progress}
          isCompact={false}
          isRenderedPreview={!!preview.previewUrl}
        />
      </div>

      {/* 2. Scene info strip */}
      {selectedScene && (
        <div className="shrink-0 flex items-center gap-2 px-4 py-2 bg-white border-b border-stone-200">
          <span className="text-xs font-bold text-stone-800">{selectedScene.label}</span>
          <span className="text-stone-300">|</span>
          <span className="text-[10px] text-stone-500 font-medium">{Math.round(selectedScene.duration)}s</span>
          {(selectedScene.text_overlays?.length ?? 0) > 0 && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-violet-600 bg-violet-50 border border-violet-200 rounded px-1.5 py-0.5">
              <svg className="w-2.5 h-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}><path strokeLinecap="round" strokeLinejoin="round" d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z"/></svg>
              {selectedScene.text_overlays!.length} text
            </span>
          )}
          {(selectedScene.image_overlays?.length ?? 0) > 0 && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-amber-600 bg-amber-50 border border-amber-200 rounded px-1.5 py-0.5">
              <svg className="w-2.5 h-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}><path strokeLinecap="round" strokeLinejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14"/></svg>
              {selectedScene.image_overlays!.length} img
            </span>
          )}
          {(selectedScene.effects?.length ?? 0) > 0 && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-sky-600 bg-sky-50 border border-sky-200 rounded px-1.5 py-0.5">
              FX {selectedScene.effects!.length}
            </span>
          )}
          {((selectedScene.transitions?.in && selectedScene.transitions.in.transition_type !== "cut") || (selectedScene.transitions?.out && selectedScene.transitions.out.transition_type !== "cut")) && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-600 bg-emerald-50 border border-emerald-200 rounded px-1.5 py-0.5">
              <svg className="w-2.5 h-2.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}><path strokeLinecap="round" strokeLinejoin="round" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4"/></svg>
              Trans
            </span>
          )}
          {selectedScene.clips?.some(c => c.muted) && (
            <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-red-500 bg-red-50 border border-red-200 rounded px-1.5 py-0.5">
              Muted
            </span>
          )}
        </div>
      )}

      {/* 3. Scrollable Middle: Tabs + Content */}
      <div className="flex-1 min-h-0 overflow-hidden">
        <div className="h-full overflow-y-scroll overscroll-contain">
          {/* Tab bar */}
          <div className="sticky top-0 z-10 bg-white border-b border-stone-200">
            <TabBar active={activeTab} onChange={setActiveTab} />
          </div>

          {/* Tab content */}
          <div className="pb-8">
            {tlLoading && !timeline && (
              <div className="flex items-center justify-center gap-2 py-12 text-stone-400 text-sm">
                <span className="w-4 h-4 border-2 border-stone-300 border-t-stone-600 rounded-full animate-spin" />
                Loading timeline...
              </div>
            )}
            {tlError && (
              <div className="mx-4 mt-3 px-3 py-2 bg-red-50 border border-red-200 rounded-lg text-xs text-red-700">
                {tlError}
              </div>
          )}
          {activeTab === "script" && (
            <ScriptTab
              scene={selectedScene}
              projectId={projectId ?? undefined}
              allScenes={timeline?.scenes}
              onPreview={handlePreview}
              onTimelineRefresh={fetchTimeline}
            />
          )}
          {activeTab === "visuals" && <VisualsTab scene={selectedScene} projectId={projectId ?? undefined} />}
          {activeTab === "audio" && <AudioTab scene={selectedScene} projectId={projectId ?? undefined} globalAudio={timeline?.global_audio} />}
        </div>
        </div>
      </div>

      {/* 4. Chat Footer — compact, doesn't block content */}
      <div className="shrink-0 z-30 flex flex-col bg-white border-t border-stone-200 shadow-[0_-2px_8px_rgba(0,0,0,0.04)]">
        {/* Clarification banner */}
        {clarification && (
          <div className="mx-3 mt-1.5 px-3 py-1.5 bg-amber-50 border border-amber-200 rounded-lg flex items-start gap-2 text-xs">
            <svg className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span className="text-amber-800 flex-1">{clarification}</span>
            <button onClick={() => setClarification(null)} className="text-amber-500 hover:text-amber-700">
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}

        {/* Chat messages — only show last 3 to keep compact */}
        {chatMessages.length > 0 && (
          <div className="max-h-20 overflow-y-auto mx-3 mt-1.5 flex flex-col gap-1 scroll-smooth">
            {chatMessages.slice(-3).map((msg, i) => (
              <div
                key={i}
                className={`text-[11px] px-2.5 py-1.5 rounded-lg max-w-[85%] leading-relaxed ${
                  msg.role === "user"
                    ? "self-end bg-stone-900 text-white"
                    : msg.role === "error"
                    ? "self-start bg-red-50 text-red-700 border border-red-200"
                    : "self-start bg-stone-100 text-stone-700"
                }`}
              >
                {msg.text}
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>
        )}

        {/* Processing indicator */}
        {isProcessing && (
          <div className="mx-3 mt-1 flex items-center gap-2 text-xs text-stone-500">
            <span className="w-3 h-3 border-2 border-stone-300 border-t-stone-600 rounded-full animate-spin" />
            <span>AI agents working...</span>
          </div>
        )}

        {/* Chat input */}
        <ChatInput onSubmit={handleChat} isProcessing={isProcessing} hasMessages={chatMessages.length > 0} />
      </div>
    </div>
  );

  const rightPanel = (
    <div className="h-full bg-surface-DEFAULT border-l border-surface-border">
      <SceneTimeline
        scenes={timeline?.scenes ?? []}
        totalDuration={totalDuration}
        selectedSceneId={selectedSceneId}
        onSelect={setSelectedSceneId}
        onPlay={(id) => {
          setSelectedSceneId(id);
          if (projectId) preview.startPreview(projectId, id);
        }}
      />
    </div>
  );

  return (
    <div className="h-screen flex flex-col bg-surface-DEFAULT overflow-hidden relative">
      <TopBar
        projectName={timeline?.project_name ?? "Untitled Project"}
        version={timeline?.version ?? 1}
        onBack={() => router.push("/")}
        onUndo={undo}
        onExport={handleExport}
        onSettings={() => setShowSettings(true)}
        onHistory={() => setShowHistory(true)}
        isExporting={render.isRendering}
        exportProgress={render.progress}
        downloadUrl={render.outputUrl}
        onDownload={handleDownload}
        renderError={render.error}
      />

      <div className="flex-1 overflow-hidden flex flex-col">
        <ThreeColumnLayout
          left={leftPanel}
          center={centerPanel}
          right={rightPanel}
        />
      </div>

      {/* Auto-processing overlay — shown while backend processes */}
      {autoProcessStatus === "processing" && (
        <div className="absolute inset-0 z-40 bg-stone-950/80 backdrop-blur-sm flex flex-col items-center justify-center gap-4">
          <div className="w-10 h-10 border-2 border-white/20 border-t-white rounded-full animate-spin" />
          <div className="text-center">
            <p className="text-white font-semibold text-sm">
              {autoProcessMsg?.toLowerCase().includes("pdf") || autoProcessMsg?.toLowerCase().includes("manuscript") || autoProcessMsg?.toLowerCase().includes("section")
                ? "Processing manuscript…"
                : autoProcessMsg?.toLowerCase().includes("visual") || autoProcessMsg?.toLowerCase().includes("narration") || autoProcessMsg?.toLowerCase().includes("assembl")
                ? "Generating video…"
                : "Analysing your video…"}
            </p>
            <p className="text-white/60 text-xs mt-1">{autoProcessMsg || "Extracting audio & generating scenes"}</p>
          </div>
        </div>
      )}

      {/* Modals */}
      {pendingBatch && (
        <SuggestionPanel
          batch={pendingBatch}
          onApprove={handleApprove}
          onReject={handleReject}
          isApplying={isApplying}
        />
      )}

      {showSettings && (
        <SettingsModal
          onClose={() => setShowSettings(false)}
          onSave={(s) => setExportSettings(s)}
        />
      )}

      {showHistory && timeline && (
        <VersionHistoryPanel
          versions={timeline.timeline_history ?? []}
          currentVersion={timeline.version}
          onRestore={async (v) => {
            /* TODO: restore version API */
            console.log("restore", v);
            setShowHistory(false);
          }}
          onClose={() => setShowHistory(false)}
        />
      )}
    </div>
  );
}
