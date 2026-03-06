"use client";
import { useState, useEffect } from "react";
import type { Scene, ImageOverlay, Effect, TransitionObject, DetectedElement } from "@/lib/types";
import { detectContent } from "@/lib/api";
import type { ContentDetection } from "@/lib/api";

interface VisualsTabProps {
  scene: Scene | null;
  projectId?: string;
  onReplace?: (imageId: string, file: File) => void;
}

const visualTypeBadge: Record<string, string> = {
  text: "bg-stone-100 text-stone-600",
  image: "bg-amber-50 text-amber-700",
  chart: "bg-green-50 text-green-700",
  animation: "bg-rose-50 text-rose-700",
  video_clip: "bg-blue-50 text-blue-700",
};

const effectColors: Record<string, string> = {
  zoom: "bg-blue-50 text-blue-700 border-blue-200",
  pan: "bg-indigo-50 text-indigo-700 border-indigo-200",
  blur: "bg-purple-50 text-purple-700 border-purple-200",
  brightness: "bg-yellow-50 text-yellow-700 border-yellow-200",
  contrast: "bg-orange-50 text-orange-700 border-orange-200",
  grayscale: "bg-stone-100 text-stone-700 border-stone-300",
  vignette: "bg-rose-50 text-rose-700 border-rose-200",
  sepia: "bg-amber-50 text-amber-700 border-amber-200",
  vintage: "bg-amber-50 text-amber-800 border-amber-300",
  warm: "bg-red-50 text-red-700 border-red-200",
  cool: "bg-cyan-50 text-cyan-700 border-cyan-200",
};

function TransitionBadge({ label, transition }: { label: string; transition: TransitionObject | null }) {
  if (!transition || transition.transition_type === "cut") return null;
  return (
    <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2">
      <div className="w-7 h-7 rounded bg-emerald-100 flex items-center justify-center shrink-0">
        <svg className="w-3.5 h-3.5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
        </svg>
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-[10px] font-bold text-emerald-800 uppercase tracking-wide">{label}</p>
        <p className="text-xs font-semibold text-emerald-700 capitalize">{transition.transition_type.replace("_", " ")}</p>
      </div>
      <span className="text-[10px] text-emerald-600 font-medium tabular-nums shrink-0">{transition.duration}s</span>
    </div>
  );
}

export default function VisualsTab({ scene, projectId, onReplace }: VisualsTabProps) {
  const [detections, setDetections] = useState<ContentDetection[]>([]);
  const [detecting, setDetecting] = useState(false);
  const [detectError, setDetectError] = useState<string | null>(null);

  // Load auto-detected elements from timeline when scene changes
  useEffect(() => {
    if (scene?.detected_elements?.length) {
      const fromTimeline: ContentDetection[] = scene.detected_elements.map((de: DetectedElement) => ({
        type: de.element_type as ContentDetection["type"],
        content: de.content,
        position: de.position,
        confidence: de.confidence,
        editable: de.editable,
        suggestion: de.suggestion,
        element_id: de.element_id,
        replaced: de.replaced,
      }));
      setDetections(fromTimeline);
    } else {
      setDetections([]);
    }
  }, [scene?.scene_id, scene?.detected_elements]);

  const handleDetect = async () => {
    if (!projectId || !scene) return;
    setDetecting(true);
    setDetectError(null);
    try {
      const res = await detectContent(projectId, scene.scene_id);
      if (res.success && res.data?.detections) {
        setDetections(res.data.detections);
      } else {
        setDetectError(res.error || "Detection failed");
      }
    } catch {
      setDetectError("Detection request failed");
    }
    setDetecting(false);
  };

  if (!scene) {
    return (
      <div className="flex-1 flex items-center justify-center text-ink-muted text-sm py-16">
        Select a scene to edit visuals.
      </div>
    );
  }

  const images: ImageOverlay[] = scene.image_overlays ?? [];
  const effects: Effect[] = scene.effects ?? [];
  const transIn = scene.transitions?.in ?? null;
  const transOut = scene.transitions?.out ?? null;
  const hasTransitions = (transIn && transIn.transition_type !== "cut") || (transOut && transOut.transition_type !== "cut");

  // Derive clip source info from the first clip (backend model uses clips[], not clip_source)
  const firstClip = scene.clips?.[0] ?? null;
  const clipSource = scene.clip_source ?? firstClip?.source_file ?? null;
  const clipStart = scene.clip_start ?? firstClip?.source_start ?? null;
  const clipEnd = scene.clip_end ?? firstClip?.source_end ?? null;

  return (
    <div className="p-4 flex flex-col gap-4">
      {/* Scene type badge */}
      <div className="flex items-center gap-2">
        <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Visual Type</h4>
        <span className={`text-[10px] font-semibold rounded px-1.5 py-0.5 ${visualTypeBadge[scene.visual_type] ?? "bg-stone-100 text-stone-600"}`}>
          {scene.visual_type.replace("_", " ")}
        </span>
      </div>

      {/* Clip source */}
      {clipSource && (
        <div className="rounded-lg border border-stone-200 bg-white p-3">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest mb-2">Clip Source</h4>
          <div className="flex items-center gap-3">
            <div className="w-14 h-9 rounded bg-stone-100 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4 text-stone-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5.25 5.653c0-.856.917-1.398 1.667-.986l11.54 6.347a1.125 1.125 0 010 1.972l-11.54 6.347a1.125 1.125 0 01-1.667-.986V5.653z" />
              </svg>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-stone-800 truncate">{clipSource.split(/[\\/]/).pop()}</p>
              {clipStart != null && clipEnd != null && (
                <p className="text-[10px] text-stone-400 mt-0.5">{Math.round(clipStart)}s &ndash; {Math.round(clipEnd)}s</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Transitions */}
      {hasTransitions && (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Transitions</h4>
          <div className="flex flex-col gap-1.5">
            <TransitionBadge label="Transition In" transition={transIn} />
            <TransitionBadge label="Transition Out" transition={transOut} />
          </div>
        </div>
      )}

      {/* Effects */}
      {effects.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Effects</h4>
          <div className="flex flex-col gap-1.5">
            {effects.map((fx) => (
              <div key={fx.effect_id} className={`flex items-center gap-3 rounded-lg border p-2.5 ${effectColors[fx.effect_type] ?? "bg-stone-50 text-stone-700 border-stone-200"}`}>
                <div className="w-8 h-8 rounded bg-white/60 flex items-center justify-center shrink-0">
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
                  </svg>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-semibold capitalize">{fx.effect_type.replace("_", " ")}</p>
                  <p className="text-[10px] opacity-70 mt-0.5">
                    Intensity: {Math.round((fx.parameters?.intensity ?? 1) * 100)}%
                    {fx.parameters?.direction && ` · ${fx.parameters.direction}`}
                  </p>
                </div>
                <span className="text-[10px] font-medium tabular-nums shrink-0 opacity-70">
                  {fx.start_time?.toFixed(1)}s&ndash;{fx.end_time?.toFixed(1)}s
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Image overlays */}
      {images.length > 0 ? (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Image Overlays</h4>
          <div className="grid grid-cols-2 gap-2">
            {images.map((img) => (
              <div key={img.image_id} className="rounded-lg border border-stone-200 bg-white p-2 flex flex-col gap-1.5">
                <div className="w-full aspect-video rounded bg-stone-100 overflow-hidden flex items-center justify-center">
                  {(() => {
                    const raw = img.source || img.file_path;
                    if (!raw) return null;
                    if (raw.startsWith("http")) return raw;
                    const normalized = raw.replace(/\\/g, "/");
                    const uploadsIdx = normalized.toLowerCase().indexOf("/uploads/");
                    return uploadsIdx !== -1 ? normalized.slice(uploadsIdx) : `/uploads/${normalized}`;
                  })() ? (
                    <img
                      src={encodeURI((() => {
                        const raw = img.source || img.file_path;
                        if (!raw) return "";
                        if (raw.startsWith("http")) return raw;
                        const normalized = raw.replace(/\\/g, "/");
                        const uploadsIdx = normalized.toLowerCase().indexOf("/uploads/");
                        return uploadsIdx !== -1 ? normalized.slice(uploadsIdx) : `/uploads/${normalized}`;
                      })())}
                      alt={img.label ?? ""}
                      className="w-full h-full object-cover"
                      onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
                    />
                  ) : (
                    <svg className="w-5 h-5 text-stone-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                  )}
                </div>
                {img.label && (
                  <p className="text-[10px] font-medium text-stone-700 truncate">{img.label}</p>
                )}
                <label className="flex items-center justify-center gap-1 text-[10px] font-medium text-stone-500
                                  hover:text-stone-700 border border-stone-200 rounded px-2 py-1
                                  bg-white hover:bg-stone-50 transition-colors cursor-pointer">
                  Replace
                  <input type="file" accept="image/*" className="hidden"
                    onChange={(e) => {
                      if (e.target.files?.[0] && onReplace) onReplace(img.image_id, e.target.files[0]);
                    }}
                  />
                </label>
              </div>
            ))}
          </div>
        </div>
      ) : !effects.length && !hasTransitions ? (
        <div className="rounded-lg border border-dashed border-stone-300 bg-stone-50 p-6 flex flex-col items-center gap-2 text-center">
          <svg className="w-6 h-6 text-stone-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
          <p className="text-xs text-stone-500 font-medium">No visual elements yet</p>
          <p className="text-[10px] text-stone-400">Ask the AI to add effects, transitions, or images via chat</p>
        </div>
      ) : null}

      {/* Content Detection (AI Vision) */}
      {projectId && scene && (
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Content Detection</h4>
            <button
              onClick={handleDetect}
              disabled={detecting}
              className="flex items-center gap-1 text-[11px] font-medium text-violet-600 hover:text-violet-800 transition-colors disabled:opacity-50"
            >
              {detecting ? (
                <>
                  <span className="w-3 h-3 border-[1.5px] border-violet-300 border-t-violet-600 rounded-full animate-spin" />
                  Scanning...
                </>
              ) : (
                <>
                  <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
                  </svg>
                  Scan Scene
                </>
              )}
            </button>
          </div>
          {detectError && (
            <p className="text-xs text-red-500">{detectError}</p>
          )}
          {detections.length > 0 ? (
            <div className="flex flex-col gap-1.5">
              {detections.map((d, i) => {
                const typeColors: Record<string, string> = {
                  text: "bg-violet-50 text-violet-700 border-violet-200",
                  diagram: "bg-blue-50 text-blue-700 border-blue-200",
                  logo: "bg-amber-50 text-amber-700 border-amber-200",
                  object: "bg-emerald-50 text-emerald-700 border-emerald-200",
                };
                const typeIcons: Record<string, string> = {
                  text: "Aa", diagram: "◇", logo: "◎", object: "□",
                };
                const isReplaced = d.replaced;
                return (
                  <div key={d.element_id || i} className={`rounded-lg border p-2.5 ${isReplaced ? "bg-stone-50 text-stone-400 border-stone-200 opacity-60" : (typeColors[d.type] ?? "bg-stone-50 text-stone-700 border-stone-200")}`}>
                    <div className="flex items-start gap-2">
                      <span className="w-6 h-6 rounded bg-white/60 flex items-center justify-center text-xs font-bold shrink-0">
                        {typeIcons[d.type] ?? "?"}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-0.5">
                          <span className="text-[10px] font-bold uppercase tracking-wide">{d.type}</span>
                          <span className="text-[10px] opacity-60">{d.position}</span>
                          <span className="text-[10px] opacity-60 tabular-nums">{Math.round(d.confidence * 100)}%</span>
                          {isReplaced && (
                            <span className="text-[9px] font-bold bg-green-100 text-green-700 rounded px-1.5 py-0.5 uppercase">Replaced</span>
                          )}
                        </div>
                        <p className={`text-xs font-semibold truncate ${isReplaced ? "line-through" : ""}`}>{d.content}</p>
                        {d.suggestion && !isReplaced && (
                          <p className="text-[10px] opacity-70 mt-0.5 italic">{d.suggestion}</p>
                        )}
                        {d.editable && !isReplaced && (
                          <span className="inline-block mt-1 text-[9px] font-bold bg-white/60 rounded px-1.5 py-0.5 uppercase tracking-wide">
                            Editable via chat
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : !detecting ? (
            <p className="text-xs text-stone-400 italic">Click &ldquo;Scan Scene&rdquo; to detect text, diagrams, logos, and objects in video frames</p>
          ) : null}
        </div>
      )}
    </div>
  );
}
