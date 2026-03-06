import type { Scene } from "@/lib/types";
import StatusBadge from "@/components/shared/StatusBadge";

interface SceneTimelineProps {
  scenes: Scene[];
  totalDuration: number;
  selectedSceneId: string | null;
  onSelect: (sceneId: string) => void;
  onPlay: (sceneId: string) => void;
  isCompact?: boolean;
}

const visualTypeIcon: Record<string, React.ReactNode> = {
  text: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h8m-8 6h16" />
    </svg>
  ),
  image: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
    </svg>
  ),
  chart: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  ),
  animation: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M7 4v16M17 4v16M3 8h4m10 0h4M3 12h18M3 16h4m10 0h4M4 20h16a1 1 0 001-1V5a1 1 0 00-1-1H4a1 1 0 00-1 1v14a1 1 0 001 1z" />
    </svg>
  ),
  video_clip: (
    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.069A1 1 0 0121 8.87v6.26a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
    </svg>
  ),
};

const visualTypeLabel: Record<string, string> = {
  text: "Text", image: "Image", chart: "Chart",
  animation: "Animation", video_clip: "Video",
};

function formatDuration(sec: number) {
  return `${Math.round(sec)}s`;
}

export default function SceneTimeline({
  scenes, totalDuration, selectedSceneId, onSelect, onPlay, isCompact
}: SceneTimelineProps) {
  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-4 pb-3 border-b border-surface-border flex items-center justify-between">
        <h2 className="text-sm font-semibold text-ink">Scene Timeline</h2>
        <span className="text-xs text-ink-secondary font-medium bg-stone-100 px-2 py-1 rounded-md">
          Total: {formatDuration(totalDuration)}
        </span>
      </div>

      {/* Scene list */}
      <div className={`flex-1 overflow-y-auto flex flex-col transition-all duration-300 ${isCompact ? "p-2 gap-1.5" : "p-3 gap-2"}`}>
        {scenes.length === 0 && (
          <div className="text-center py-12 text-ink-muted text-sm">
            No scenes yet
          </div>
        )}
        {scenes.map((scene) => {
          const isSelected = scene.scene_id === selectedSceneId;
          return (
            <div
              key={scene.scene_id}
              onClick={() => onSelect(scene.scene_id)}
              className={`rounded-xl border cursor-pointer transition-all duration-300 ${isCompact ? "p-2" : "p-3"} ${
                isSelected
                  ? "bg-white border-ink shadow-card ring-1 ring-ink"
                  : "bg-white border-surface-border hover:border-stone-300 shadow-card hover:shadow-md"
              }`}
            >
              {/* Row 1: scene number + duration + status badge + buttons */}
              <div className={`flex items-center gap-2 ${!isCompact && "mb-1.5"}`}>
                <span className="text-xs font-semibold text-ink-secondary">
                  Scene {scene.scene_index + 1}
                </span>
                <span className="text-xs text-ink-muted bg-stone-50 border border-stone-200 rounded px-1.5 py-0.5 font-medium tabular-nums">
                  {formatDuration(scene.duration)}
                </span>
                <StatusBadge status={scene.status} />
                <div className="flex-1" />
                {/* Play button */}
                <button
                  onClick={(e) => { e.stopPropagation(); onPlay(scene.scene_id); }}
                  className="w-7 h-7 flex items-center justify-center rounded-md text-ink-secondary hover:text-ink hover:bg-stone-100 transition-colors"
                  title="Preview scene"
                >
                  <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M8 5v14l11-7z" />
                  </svg>
                </button>
                {/* Edit button */}
                <button
                  onClick={(e) => { e.stopPropagation(); onSelect(scene.scene_id); }}
                  className="w-7 h-7 flex items-center justify-center rounded-md text-ink-secondary hover:text-ink hover:bg-stone-100 transition-colors"
                  title="Edit scene"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                </button>
              </div>

              {/* Row 2 & 3: scene label, type, and edit badges */}
              {!isCompact && (
                <div className="animate-in fade-in slide-in-from-top-1 duration-300">
                  <p className="text-sm font-semibold text-ink leading-snug mb-1.5 line-clamp-2">
                    {scene.label}
                  </p>
                  <div className="flex items-center gap-1.5 text-xs text-ink-secondary flex-wrap">
                    <span className="text-ink-muted">{visualTypeIcon[scene.visual_type]}</span>
                    <span>{visualTypeLabel[scene.visual_type] ?? scene.visual_type}</span>
                    {(scene.text_overlays?.length ?? 0) > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[9px] font-bold text-violet-600 bg-violet-50 border border-violet-200 rounded px-1 py-px">
                        Aa {scene.text_overlays!.length}
                      </span>
                    )}
                    {(scene.image_overlays?.length ?? 0) > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[9px] font-bold text-amber-600 bg-amber-50 border border-amber-200 rounded px-1 py-px">
                        Img {scene.image_overlays!.length}
                      </span>
                    )}
                    {(scene.effects?.length ?? 0) > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[9px] font-bold text-sky-600 bg-sky-50 border border-sky-200 rounded px-1 py-px">
                        FX {scene.effects!.length}
                      </span>
                    )}
                    {((scene.transitions?.in && scene.transitions.in.transition_type !== "cut") || (scene.transitions?.out && scene.transitions.out.transition_type !== "cut")) && (
                      <span className="inline-flex items-center gap-0.5 text-[9px] font-bold text-emerald-600 bg-emerald-50 border border-emerald-200 rounded px-1 py-px">
                        Trans
                      </span>
                    )}
                    {scene.clips?.some(c => c.muted) && (
                      <span className="inline-flex items-center gap-0.5 text-[9px] font-bold text-red-500 bg-red-50 border border-red-200 rounded px-1 py-px">
                        Muted
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
