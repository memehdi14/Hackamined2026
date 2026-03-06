"use client";
import { useRef, useState, useEffect, useCallback, useMemo, forwardRef, useImperativeHandle } from "react";
import type { Scene, TextOverlay, ImageOverlay, Effect } from "@/lib/types";

export interface VideoPlayerHandle {
  togglePlay: () => void;
}

interface VideoPlayerProps {
  previewUrl: string | null;
  scene?: Scene | null;
  sceneLabel?: string;
  isGenerating?: boolean;
  progress?: number;
  isCompact?: boolean;
  isRenderedPreview?: boolean;
}

function formatTime(sec: number) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

/* Map position (0-100 range or pixel) to percentage */
function toPercent(val: number): string {
  // If already 0-1 range (fractional), scale to %
  if (val >= 0 && val <= 1) return `${val * 100}%`;
  // If 0-100 range treat as %
  if (val <= 100) return `${val}%`;
  // Fallback: treat as px on a 1920-wide canvas → %
  return `${(val / 1920) * 100}%`;
}

/* CSS filter string for effects */
function effectToFilter(effects: Effect[]): string {
  const parts: string[] = [];
  for (const e of effects) {
    const intensity = e.parameters?.intensity ?? 0.5;
    switch (e.effect_type) {
      case "blur": parts.push(`blur(${Math.round(intensity * 10)}px)`); break;
      case "brightness": parts.push(`brightness(${0.5 + intensity})`); break;
      case "contrast": parts.push(`contrast(${0.5 + intensity})`); break;
      case "grayscale": parts.push(`grayscale(${intensity})`); break;
      case "sepia": parts.push(`sepia(${intensity})`); break;
      case "vintage": parts.push(`sepia(${intensity * 0.6}) contrast(${0.8 + intensity * 0.3})`); break;
      case "warm": parts.push(`sepia(${intensity * 0.3}) saturate(${1 + intensity * 0.5})`); break;
      case "cool": parts.push(`saturate(${0.8 + intensity * 0.2}) hue-rotate(${Math.round(intensity * 30)}deg)`); break;
      case "vignette": break; // handled separately with overlay
    }
  }
  return parts.join(" ");
}

const VideoPlayer = forwardRef<VideoPlayerHandle, VideoPlayerProps>(function VideoPlayer({ previewUrl, scene, sceneLabel, isGenerating, progress, isCompact, isRenderedPreview }, ref) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const audioRefs = useRef<HTMLAudioElement[]>([]);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  // Build audio URLs for scene audio tracks (voiceover, etc.)
  const audioTracks = (scene?.audio_tracks ?? []).map((track) => {
    let src = "";
    if (track.file_path?.startsWith("http")) {
      src = track.file_path;
    } else if (track.file_path) {
      const normalized = track.file_path.replace(/\\/g, "/");
      const uploadsIdx = normalized.toLowerCase().indexOf("/uploads/");
      if (uploadsIdx !== -1) {
        src = normalized.slice(uploadsIdx);
      } else {
        src = `/uploads/${normalized}`;
      }
    }
    return { ...track, src: encodeURI(src) };
  }).filter((t) => t.src);

  useEffect(() => {
    setPlaying(false);
    setCurrentTime(0);
    setDuration(0);
  }, [previewUrl]);

  // Compute scene clip boundaries for source video playback
  const clipStart = useMemo(() => {
    if (isRenderedPreview || !scene?.clips?.length) return 0;
    return scene.clips[0].source_start ?? scene.start_time ?? 0;
  }, [scene?.scene_id, scene?.clips, scene?.start_time, isRenderedPreview]);

  const clipEnd = useMemo(() => {
    if (isRenderedPreview || !scene?.clips?.length) return 0;
    const last = scene.clips[scene.clips.length - 1];
    return last.source_end ?? scene.end_time ?? 0;
  }, [scene?.scene_id, scene?.clips, scene?.end_time, isRenderedPreview]);

  const useSceneBounds = !isRenderedPreview && !!scene?.clips?.length && clipEnd > clipStart;
  const sceneDuration = useSceneBounds ? clipEnd - clipStart : duration;
  const sceneRelativeTime = useSceneBounds ? Math.max(0, currentTime - clipStart) : currentTime;

  // Auto-seek to scene clip start when viewing source video (not a rendered preview)
  useEffect(() => {
    const v = videoRef.current;
    if (!v || !scene || isRenderedPreview) return;
    const seekTo = clipStart;
    if (Math.abs(v.currentTime - seekTo) > 0.5) {
      v.currentTime = seekTo;
      setCurrentTime(seekTo);
    }
  }, [scene?.scene_id, isRenderedPreview, clipStart]);

  // Auto-pause at clip end boundary
  useEffect(() => {
    if (!playing || !useSceneBounds) return;
    if (currentTime >= clipEnd - 0.05) {
      const v = videoRef.current;
      if (v) v.pause();
      audioRefs.current.forEach((a) => a?.pause());
      setPlaying(false);
    }
  }, [playing, currentTime, useSceneBounds, clipEnd]);

  const togglePlay = useCallback(() => {
    const v = videoRef.current;
    if (!v) return;
    if (playing) {
      v.pause();
      audioRefs.current.forEach((a) => a?.pause());
      setPlaying(false);
    } else {
      // If we're at or past the clip end, seek back to clipStart before playing
      if (useSceneBounds && v.currentTime >= clipEnd - 0.1) {
        v.currentTime = clipStart;
        setCurrentTime(clipStart);
      }
      v.play().catch(() => { /* AbortError: play() interrupted by pause() — safe to ignore */ });
      // Play audio tracks that should be active at current time
      audioRefs.current.forEach((a, i) => {
        if (!a) return;
        const track = audioTracks[i];
        if (track && currentTime >= (track.start_time ?? 0) && currentTime <= (track.end_time ?? Infinity)) {
          a.currentTime = currentTime - (track.start_time ?? 0);
          a.play().catch(() => {});
        }
      });
      setPlaying(true);
    }
  }, [playing, audioTracks, currentTime, useSceneBounds, clipEnd, clipStart]);

  useImperativeHandle(ref, () => ({ togglePlay }), [togglePlay]);

  const handleScrubber = (e: React.ChangeEvent<HTMLInputElement>) => {
    const v = videoRef.current;
    if (!v) return;
    const rel = Number(e.target.value);
    // Convert scene-relative scrubber value to absolute video time
    const abs = useSceneBounds ? clipStart + rel : rel;
    v.currentTime = abs;
    setCurrentTime(abs);
    // Sync audio tracks to new position
    audioRefs.current.forEach((a, i) => {
      if (!a) return;
      const track = audioTracks[i];
      if (track && rel >= (track.start_time ?? 0) && rel <= (track.end_time ?? Infinity)) {
        a.currentTime = rel - (track.start_time ?? 0);
      }
    });
  };

  // Sync audio tracks with video time — start/stop audio as scene progresses
  useEffect(() => {
    if (!playing) return;
    audioRefs.current.forEach((a, i) => {
      if (!a) return;
      const track = audioTracks[i];
      if (!track) return;
      const inRange = currentTime >= (track.start_time ?? 0) && currentTime <= (track.end_time ?? Infinity);
      if (inRange && a.paused) {
        a.currentTime = currentTime - (track.start_time ?? 0);
        a.play().catch(() => {});
      } else if (!inRange && !a.paused) {
        a.pause();
      }
    });
  }, [playing, currentTime, audioTracks]);

  // Determine which overlays are visible at currentTime relative to scene start
  const sceneStart = scene?.start_time ?? 0;
  const relTime = currentTime; // video currentTime is already scene-relative in preview context

  // Skip CSS overlays when preview is already rendered (overlays burned in)
  const showCssOverlays = !isRenderedPreview;

  const visibleTexts = showCssOverlays
    ? (scene?.text_overlays ?? []).filter(
        (t) => relTime >= (t.start_time ?? 0) && relTime <= (t.end_time ?? Infinity)
      )
    : [];
  const visibleImages = showCssOverlays
    ? (scene?.image_overlays ?? []).filter(
        (img) => relTime >= (img.start_time ?? 0) && relTime <= (img.end_time ?? Infinity)
      )
    : [];
  const activeEffects = showCssOverlays
    ? (scene?.effects ?? []).filter(
        (e) => relTime >= (e.start_time ?? 0) && relTime <= (e.end_time ?? Infinity)
      )
    : [];
  const hasVignette = activeEffects.some((e) => e.effect_type === "vignette");
  const cssFilter = effectToFilter(activeEffects);

  const label = sceneLabel ?? scene?.label;

  return (
    <div className={`w-full transition-all duration-300 ${isCompact ? "flex items-center gap-3" : "flex flex-col"}`}>
      {/* Video area */}
      <div 
        className={`relative bg-stone-900 rounded-lg overflow-hidden shrink-0 transition-all duration-300 ring-1 ring-white/10 ${isCompact ? "h-[72px] w-[128px]" : "w-full"}`} 
        style={{ aspectRatio: isCompact ? undefined : "16/9", maxHeight: isCompact ? "72px" : "280px" }}
      >
        {previewUrl ? (
          <>
            <video
              ref={videoRef}
              src={previewUrl}
              className="w-full h-full object-contain"
              style={{ filter: cssFilter || undefined }}
              onTimeUpdate={() => setCurrentTime(videoRef.current?.currentTime ?? 0)}
              onLoadedMetadata={() => setDuration(videoRef.current?.duration ?? 0)}
              onEnded={() => {
                setPlaying(false);
                audioRefs.current.forEach((a) => a?.pause());
              }}
            />
            {/* Hidden audio elements for scene audio tracks (voiceover, SFX) */}
            {audioTracks.map((track, i) => (
              <audio
                key={track.audio_id ?? i}
                ref={(el) => { if (el) audioRefs.current[i] = el; }}
                src={track.src}
                preload="auto"
                style={{ display: "none" }}
              />
            ))}

            {/* ─── Overlay layer (text + images rendered ON video) ─── */}
            {!isCompact && (
              <div className="absolute inset-0 pointer-events-none overflow-hidden">
                {/* Vignette effect */}
                {hasVignette && (
                  <div className="absolute inset-0" style={{
                    background: "radial-gradient(ellipse at center, transparent 50%, rgba(0,0,0,0.6) 100%)"
                  }} />
                )}

                {/* Text overlays */}
                {visibleTexts.map((t) => (
                  <div
                    key={t.text_id}
                    className="absolute transition-opacity duration-300"
                    style={{
                      left: toPercent(t.position?.x ?? 50),
                      top: toPercent(t.position?.y ?? 50),
                      transform: "translate(-50%, -50%)",
                      fontSize: `${Math.max(10, Math.min((t.style?.font_size ?? 24) * 0.6, 48))}px`,
                      fontFamily: t.style?.font_family || "sans-serif",
                      color: t.style?.color || "#FFFFFF",
                      backgroundColor: t.style?.background_color && t.style.background_color !== "transparent"
                        ? t.style.background_color
                        : undefined,
                      fontWeight: t.style?.bold ? "bold" : "normal",
                      fontStyle: t.style?.italic ? "italic" : "normal",
                      textAlign: (t.style?.alignment as "left" | "center" | "right") || "center",
                      textShadow: "0 2px 8px rgba(0,0,0,0.7), 0 1px 3px rgba(0,0,0,0.5)",
                      padding: "2px 8px",
                      borderRadius: "4px",
                      maxWidth: "80%",
                      whiteSpace: "pre-wrap" as const,
                      lineHeight: 1.3,
                    }}
                  >
                    {t.content}
                  </div>
                ))}

                {/* Image overlays */}
                {visibleImages.map((img) => {
                  // Build correct URL from file_path
                  let src = "";
                  if (img.file_path?.startsWith("http")) {
                    src = img.file_path;
                  } else if (img.file_path) {
                    // Normalize Windows backslashes
                    const normalized = img.file_path.replace(/\\/g, "/");
                    const uploadsIdx = normalized.toLowerCase().indexOf("/uploads/");
                    if (uploadsIdx !== -1) {
                      src = normalized.slice(uploadsIdx);
                    } else {
                      src = `/uploads/${normalized}`;
                    }
                  }
                  if (!src) return null;
                  return (
                    <img
                      key={img.image_id}
                      src={encodeURI(src)}
                      alt={img.label || "overlay"}
                      className="absolute object-contain"
                      style={{
                        left: toPercent(img.position?.x ?? 0.1),
                        top: toPercent(img.position?.y ?? 0.1),
                        width: img.size?.width ? `${Math.min(img.size.width / 19.2, 50)}%` : "20%",
                        height: "auto",
                        opacity: img.opacity ?? 1,
                      }}
                      onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
                    />
                  );
                })}
              </div>
            )}
          </>
        ) : (
          /* Placeholder */
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2">
            <div className="w-10 h-10 rounded-xl bg-white/[0.06] flex items-center justify-center">
              <svg className="w-5 h-5 text-white/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5.25 5.653c0-.856.917-1.398 1.667-.986l11.54 6.347a1.125 1.125 0 010 1.972l-11.54 6.347a1.125 1.125 0 01-1.667-.986V5.653z" />
              </svg>
            </div>
            {!isCompact && <p className="text-white/40 text-xs font-medium">No preview loaded</p>}
            {!isCompact && label && <p className="text-white/25 text-[10px]">{label}</p>}
          </div>
        )}

        {/* Generating overlay */}
        {isGenerating && (
          <div className="absolute inset-0 bg-black/60 flex flex-col items-center justify-center gap-3">
            <div className="w-8 h-8 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            <p className="text-white text-sm font-medium">Generating preview…</p>
            {progress != null && (
              <div className="w-40 h-1.5 bg-white/20 rounded-full overflow-hidden">
                <div className="h-full bg-white rounded-full transition-all" style={{ width: `${progress}%` }} />
              </div>
            )}
          </div>
        )}
      </div>

      {/* Controls */}
      <div className={`flex items-center gap-2.5 transition-all duration-300 ${isCompact ? "flex-1" : "mt-2 w-full px-0.5"}`}>
        {/* Play/Pause */}
        <button
          onClick={togglePlay}
          disabled={!previewUrl || isGenerating}
          className={`flex items-center justify-center rounded-lg transition-all shrink-0 disabled:opacity-30 ${
            isCompact
              ? "w-7 h-7 bg-white/10 hover:bg-white/20 text-white"
              : "w-8 h-8 bg-white/10 hover:bg-white/20 text-white"
          }`}
        >
          {playing ? (
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
              <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z" />
            </svg>
          ) : (
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
              <path d="M8 5v14l11-7z" />
            </svg>
          )}
        </button>

        {/* Scrubber */}
        <div className="flex-1 relative h-4 flex items-center group">
          <div className="absolute inset-x-0 h-1 bg-white/15 rounded-full" />
          {sceneDuration > 0 && (
            <div
              className="absolute h-1 bg-white/70 rounded-full transition-all group-hover:h-1.5"
              style={{ width: `${(sceneRelativeTime / sceneDuration) * 100}%` }}
            />
          )}
          <input
            type="range"
            min={0}
            max={sceneDuration || 100}
            step={0.1}
            value={Math.max(0, sceneRelativeTime)}
            onChange={handleScrubber}
            disabled={!previewUrl || isGenerating}
            className="absolute inset-0 w-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
          />
        </div>

        {/* Timestamp */}
        <span className="text-[11px] font-medium text-white/50 tabular-nums shrink-0">
          {formatTime(Math.max(0, sceneRelativeTime))}{!isCompact && ` / ${formatTime(sceneDuration)}`}
        </span>
      </div>
    </div>
  );
});

export default VideoPlayer;
