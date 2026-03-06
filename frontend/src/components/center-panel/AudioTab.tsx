"use client";
import type { Scene, Clip, AudioTrack } from "@/lib/types";

interface AudioTabProps {
  scene: Scene | null;
  projectId?: string;
  globalAudio?: AudioTrack[];
}

function clipBaseName(path: string): string {
  const parts = path.replace(/\\/g, "/").split("/");
  return parts[parts.length - 1] || "Audio source";
}

const audioTypeColors: Record<string, string> = {
  background_music: "bg-purple-50 text-purple-700 border-purple-200",
  voiceover: "bg-sky-50 text-sky-700 border-sky-200",
  sound_effect: "bg-amber-50 text-amber-700 border-amber-200",
};

const audioTypeLabels: Record<string, string> = {
  background_music: "Background Music",
  voiceover: "Voiceover",
  sound_effect: "Sound Effect",
};

function AudioTrackRow({ track }: { track: AudioTrack }) {
  const typeClass = audioTypeColors[track.audio_type ?? track.type ?? ""] ?? "bg-stone-50 text-stone-700 border-stone-200";
  const typeLabel = audioTypeLabels[track.audio_type ?? track.type ?? ""] ?? track.audio_type ?? "Audio";
  return (
    <div className={`flex items-center gap-3 rounded-lg border p-2.5 ${typeClass}`}>
      <div className="w-8 h-8 rounded bg-white/60 flex items-center justify-center shrink-0">
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
        </svg>
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <p className="text-xs font-semibold truncate">{clipBaseName(track.file_path || track.source || "Unknown")}</p>
          <span className="text-[9px] font-bold uppercase tracking-wide opacity-60 shrink-0">{typeLabel}</span>
        </div>
        <p className="text-[10px] opacity-70 mt-0.5">
          {track.start_time?.toFixed(1)}s &ndash; {track.end_time?.toFixed(1)}s
          {track.loop && <span className="ml-2 font-semibold">Loop</span>}
          {(track.fade_in > 0 || track.fade_out > 0) && (
            <span className="ml-2">Fade: {track.fade_in > 0 ? `in ${track.fade_in}s` : ""}{track.fade_in > 0 && track.fade_out > 0 ? " / " : ""}{track.fade_out > 0 ? `out ${track.fade_out}s` : ""}</span>
          )}
        </p>
      </div>
      <div className="flex items-center gap-1 text-[10px] font-medium shrink-0 bg-white/50 rounded px-1.5 py-0.5">
        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15.536 8.464a5 5 0 010 7.072M12 6v12m-3.536-9.536a5 5 0 000 7.072" />
        </svg>
        {Math.round((track.volume ?? 0.8) * 100)}%
      </div>
    </div>
  );
}

export default function AudioTab({ scene, projectId, globalAudio }: AudioTabProps) {
  if (!scene) {
    return (
      <div className="flex-1 flex items-center justify-center text-ink-muted text-sm py-16">
        Select a scene to edit audio.
      </div>
    );
  }

  // Audio info comes from the scene's clips (each clip has volume + mute state)
  const clips = scene.clips ?? [];
  const audioTracks: AudioTrack[] = scene.audio_tracks ?? [];
  const globalTracks: AudioTrack[] = globalAudio ?? [];

  return (
    <div className="p-4 flex flex-col gap-4">
      {/* Clip Audio */}
      {clips.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Clip Audio</h4>
          {clips.map((clip) => (
            <div key={clip.clip_id} className="flex items-center gap-3 rounded-lg bg-white border border-stone-200 p-2.5">
              <div className="w-8 h-8 rounded bg-stone-100 flex items-center justify-center shrink-0">
                <svg className="w-4 h-4 text-stone-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
                </svg>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-stone-800 truncate">{clipBaseName(clip.source_file)}</p>
                <p className="text-[10px] text-stone-400 mt-0.5">
                  {clip.source_start.toFixed(1)}s &ndash; {clip.source_end.toFixed(1)}s
                  {clip.muted && <span className="ml-2 text-red-500 font-semibold">Muted</span>}
                </p>
              </div>
              <div className="flex items-center gap-1 text-[10px] font-medium text-stone-500 shrink-0 bg-stone-100 rounded px-1.5 py-0.5">
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M15.536 8.464a5 5 0 010 7.072M12 6v12m-3.536-9.536a5 5 0 000 7.072" />
                </svg>
                {clip.muted ? "0%" : `${Math.round((clip.volume ?? 0.8) * 100)}%`}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Scene Audio Tracks */}
      {audioTracks.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Scene Audio Tracks</h4>
          {audioTracks.map((track) => (
            <AudioTrackRow key={track.audio_id || track.track_id} track={track} />
          ))}
        </div>
      )}

      {/* Global Audio */}
      {globalTracks.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="text-[10px] font-bold text-stone-400 uppercase tracking-widest">Global Audio</h4>
          {globalTracks.map((track) => (
            <AudioTrackRow key={track.audio_id || track.track_id} track={track} />
          ))}
        </div>
      )}

      {/* Empty state */}
      {clips.length === 0 && audioTracks.length === 0 && globalTracks.length === 0 && (
        <div className="rounded-lg border border-dashed border-stone-300 bg-stone-50 p-6 flex flex-col items-center gap-2 text-center">
          <svg className="w-6 h-6 text-stone-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
          </svg>
          <p className="text-xs text-stone-500 font-medium">No audio clips</p>
          <p className="text-[10px] text-stone-400">Ask the AI to add audio via chat</p>
        </div>
      )}
    </div>
  );
}
