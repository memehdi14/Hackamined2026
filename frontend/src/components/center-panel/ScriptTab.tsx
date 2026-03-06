"use client";
import { useState, useEffect } from "react";
import type { Scene } from "@/lib/types";
import { generateNarration } from "@/lib/api";

interface ScriptTabProps {
  scene: Scene | null;
  projectId?: string;
  allScenes?: Scene[];
  onRegenerate?: () => void;
  onPreview?: () => void;
  onScriptChange?: (text: string) => void;
  onTimelineRefresh?: () => void;
}

export default function ScriptTab({ scene, projectId, allScenes, onRegenerate, onPreview, onScriptChange, onTimelineRefresh }: ScriptTabProps) {
  const [editMode, setEditMode] = useState(false);
  const [scriptText, setScriptText] = useState(scene?.narration_script ?? "");
  const [generating, setGenerating] = useState(false);
  const [generatingAll, setGeneratingAll] = useState(false);
  const [genAllProgress, setGenAllProgress] = useState("");

  // Sync local text when the selected scene changes
  useEffect(() => {
    setScriptText(scene?.narration_script ?? "");
    setEditMode(false);
  }, [scene?.scene_id, scene?.narration_script]);

  if (!scene) {
    return (
      <div className="flex-1 flex items-center justify-center text-ink-muted text-sm py-16">
        Select a scene to edit.
      </div>
    );
  }

  const wordCount = scriptText.trim() ? scriptText.trim().split(/\s+/).length : 0;

  // Scenes that still need narration generated
  const scenesWithoutNarration = (allScenes ?? []).filter(s => !s.narration_script);

  const handleGenerateAll = async () => {
    if (!projectId || scenesWithoutNarration.length === 0) return;
    setGeneratingAll(true);
    for (let i = 0; i < scenesWithoutNarration.length; i++) {
      const s = scenesWithoutNarration[i];
      setGenAllProgress(`Generating scene ${i + 1}/${scenesWithoutNarration.length}: ${s.label}`);
      await generateNarration(projectId, s.scene_id);
    }
    setGenAllProgress("");
    setGeneratingAll(false);
    onTimelineRefresh?.();
  };

  return (
    <div className="p-4 flex flex-col gap-4">
      {/* Generate All Scripts banner */}
      {projectId && scenesWithoutNarration.length > 0 && (
        <div className="flex items-center gap-2 rounded-lg bg-violet-50 border border-violet-200 px-3 py-2">
          <svg className="w-4 h-4 text-violet-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 00-2.455 2.456z" />
          </svg>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-semibold text-violet-800">
              {generatingAll ? genAllProgress : `${scenesWithoutNarration.length} scene${scenesWithoutNarration.length > 1 ? "s" : ""} without narration`}
            </p>
          </div>
          <button
            onClick={handleGenerateAll}
            disabled={generatingAll || generating}
            className="flex items-center gap-1.5 text-[11px] font-bold text-white bg-violet-600 hover:bg-violet-700 disabled:opacity-50
                       rounded-lg px-3 py-1.5 transition-colors shrink-0"
          >
            {generatingAll ? (
              <>
                <span className="w-3 h-3 border-[1.5px] border-white/30 border-t-white rounded-full animate-spin" />
                Generating...
              </>
            ) : (
              "Generate All Scripts + TTS"
            )}
          </button>
        </div>
      )}

      {/* Scene header */}
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h3 className="text-sm font-bold text-stone-900">{scene.label}</h3>
          <div className="flex items-center gap-2 text-[11px] text-stone-500">
            <span>{Math.round(scene.duration)}s</span>
            <span className="text-stone-300">&middot;</span>
            <span>{wordCount} words</span>
          </div>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            onClick={onPreview}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-white bg-stone-900 hover:bg-stone-800
                       rounded-lg px-2.5 py-1.5 transition-colors"
          >
            <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24">
              <path d="M8 5v14l11-7z" />
            </svg>
            Preview
          </button>
        </div>
      </div>

      {/* Narration Script */}
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center justify-between">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Narration</h4>
          <div className="flex items-center gap-2">
            {!scriptText && projectId && scene && (
              <button
                onClick={async () => {
                  setGenerating(true);
                  const res = await generateNarration(projectId, scene.scene_id);
                  if (res.success && res.data?.narration) {
                    setScriptText(res.data.narration);
                    onTimelineRefresh?.();
                  }
                  setGenerating(false);
                }}
                disabled={generating}
                className="flex items-center gap-1 text-[11px] font-medium text-violet-600 hover:text-violet-800 transition-colors disabled:opacity-50"
              >
                {generating ? (
                  <>
                    <span className="w-3 h-3 border-[1.5px] border-violet-300 border-t-violet-600 rounded-full animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 00-2.455 2.456z" />
                    </svg>
                    AI Generate
                  </>
                )}
              </button>
            )}
            <button
              onClick={() => {
                if (editMode && onScriptChange) onScriptChange(scriptText);
                setEditMode(!editMode);
              }}
              className="text-[11px] font-medium text-stone-500 hover:text-stone-800 transition-colors"
            >
              {editMode ? "Done" : "Edit"}
            </button>
          </div>
        </div>
        {editMode ? (
          <textarea
            className="w-full rounded-lg border border-stone-200 bg-white p-3 text-sm text-stone-800
                       focus:outline-none focus:ring-2 focus:ring-stone-300 resize-none min-h-[100px]"
            value={scriptText}
            onChange={(e) => setScriptText(e.target.value)}
          />
        ) : (
          <div className="w-full rounded-lg bg-white border border-stone-200 p-3 text-sm text-stone-700 leading-relaxed min-h-[60px]">
            {scriptText || <span className="text-stone-400 italic">No script yet.</span>}
          </div>
        )}
      </div>

      {/* Text Overlays */}
      {(scene.text_overlays?.length ?? 0) > 0 && (
        <div className="flex flex-col gap-1.5">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Text Overlays</h4>
          <div className="flex flex-col gap-2">
            {scene.text_overlays!.map((t) => (
              <div key={t.text_id} className="flex items-center gap-3 rounded-lg bg-white border border-stone-200 p-2.5">
                <div className="flex items-center justify-center w-8 h-8 rounded bg-violet-50 shrink-0">
                  <span className="text-violet-600 font-bold text-xs">Aa</span>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold text-stone-800 truncate">&quot;{t.content}&quot;</p>
                  <p className="text-[10px] text-stone-400 mt-0.5">
                    {t.style?.font_size ?? 24}px &middot; {t.style?.color ?? "white"}{t.style?.bold ? " &middot; Bold" : ""}
                  </p>
                </div>
                <span className="text-[10px] text-stone-400 shrink-0 tabular-nums">
                  {t.start_time?.toFixed(1)}s&ndash;{t.end_time?.toFixed(1)}s
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* AI Visual Suggestion */}
      {scene.ai_suggestion && (
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-3">
          <div className="flex items-center gap-1.5 mb-1.5">
            <svg className="w-3.5 h-3.5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
            </svg>
            <span className="text-[10px] font-bold text-amber-700 uppercase tracking-wide">AI Suggestion</span>
          </div>
          <p className="text-xs text-amber-900 leading-relaxed">{scene.ai_suggestion}</p>
        </div>
      )}
    </div>
  );
}
