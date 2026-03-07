"use client";
import { useState, useRef, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { createProject } from "@/lib/api";

const ACCEPTED = [".mp4", ".mov", ".webm", ".avi", ".mkv", ".pdf"];
const MAX_MB = 500;

/* ── Professional SVG Icons ── */
const Icons = {
  agentPipeline: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 00-2.455 2.456zM16.894 20.567L16.5 21.75l-.394-1.183a2.25 2.25 0 00-1.423-1.423L13.5 18.75l1.183-.394a2.25 2.25 0 001.423-1.423l.394-1.183.394 1.183a2.25 2.25 0 001.423 1.423l1.183.394-1.183.394a2.25 2.25 0 00-1.423 1.423z" />
    </svg>
  ),
  sceneDetection: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3.375 19.5h17.25m-17.25 0a1.125 1.125 0 01-1.125-1.125M3.375 19.5h1.5C5.496 19.5 6 18.996 6 18.375m-3.75 0V5.625m0 12.75v-1.5c0-.621.504-1.125 1.125-1.125m18.375 2.625V5.625m0 12.75c0 .621-.504 1.125-1.125 1.125m1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125m0 3.75h-1.5A1.125 1.125 0 0118 18.375M20.625 4.5H3.375m17.25 0c.621 0 1.125.504 1.125 1.125M20.625 4.5h-1.5C18.504 4.5 18 5.004 18 5.625m3.75 0v1.5c0 .621-.504 1.125-1.125 1.125M3.375 4.5c-.621 0-1.125.504-1.125 1.125M3.375 4.5h1.5C5.496 4.5 6 5.004 6 5.625m-3.75 0v1.5c0 .621.504 1.125 1.125 1.125m0 0h1.5m-1.5 0c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125m1.5-3.75C5.496 8.25 6 7.746 6 7.125v-1.5M4.875 8.25C5.496 8.25 6 8.754 6 9.375v1.5m0-5.25v5.25m0-5.25C6 5.004 6.504 4.5 7.125 4.5h9.75c.621 0 1.125.504 1.125 1.125m1.125 2.625h1.5m-1.5 0A1.125 1.125 0 0118 7.125v-1.5m1.125 2.625c-.621 0-1.125.504-1.125 1.125v1.5m2.625-2.625c.621 0 1.125.504 1.125 1.125v1.5c0 .621-.504 1.125-1.125 1.125M18 5.625v5.25M7.125 12h9.75m-9.75 0A1.125 1.125 0 016 10.875M7.125 12C6.504 12 6 12.504 6 13.125m0-2.25c0 .621.504 1.125 1.125 1.125M18 10.875c0 .621-.504 1.125-1.125 1.125M18 10.875c0 .621.504 1.125 1.125 1.125m-2.25 0c.621 0 1.125.504 1.125 1.125m-12 5.25v-5.25m0 5.25c0 .621.504 1.125 1.125 1.125h9.75c.621 0 1.125-.504 1.125-1.125m-12 0v-1.5c0-.621-.504-1.125-1.125-1.125M18 18.375v-5.25m0 5.25v-1.5c0-.621.504-1.125 1.125-1.125M18 13.125v1.5c0 .621.504 1.125 1.125 1.125M18 13.125c0-.621.504-1.125 1.125-1.125M6 13.125v1.5c0 .621-.504 1.125-1.125 1.125M6 13.125C6 12.504 5.496 12 4.875 12m-1.5 0h1.5m-1.5 0c-.621 0-1.125-.504-1.125-1.125v-1.5c0-.621.504-1.125 1.125-1.125m1.5 3.75c-.621 0-1.125-.504-1.125-1.125v-1.5c0-.621.504-1.125 1.125-1.125" />
    </svg>
  ),
  contentDetection: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178z" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
    </svg>
  ),
  pdfPipeline: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
    </svg>
  ),
  narration: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 18.75a6 6 0 006-6v-1.5m-6 7.5a6 6 0 01-6-6v-1.5m6 7.5v3.75m-3.75 0h7.5M12 15.75a3 3 0 01-3-3V4.5a3 3 0 116 0v8.25a3 3 0 01-3 3z" />
    </svg>
  ),
  export: (
    <svg viewBox="0 0 24 24" fill="none" className="w-6 h-6" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
    </svg>
  ),
};

const BackgroundIcons = {
  clapper: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.4-2.2 1.5-2.5l13.5-4c1.1-.3 2.2.4 2.5 1.5l1 2.4z"/><path d="m2.6 13.9 16.8 5.4c1.1.4 2.3-.2 2.6-1.3l1-3.2c.4-1.1-.2-2.3-1.3-2.6L4.9 6.8c-1.1-.4-2.3.2-2.6 1.3l-1 3.2c-.4 1.1.2 2.3 1.3 2.6z"/><path d="m6 4.6 3 8"/><path d="m11 3 3 8"/><path d="m16 1.4 3 8"/></svg>
  ),
  scissors: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/></svg>
  ),
  film: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><rect width="20" height="20" x="2" y="2" rx="2.18" ry="2.18"/><line x1="7" y1="2" x2="7" y2="22"/><line x1="17" y1="2" x2="17" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="2" y1="7" x2="7" y2="7"/><line x1="2" y1="17" x2="7" y2="17"/><line x1="17" y1="17" x2="22" y2="17"/><line x1="17" y1="7" x2="22" y2="7"/></svg>
  ),
  wand: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M15 4V2"/><path d="M15 16v-2"/><path d="M8 9h2"/><path d="M20 9h2"/><path d="M17.8 11.8L19 13"/><path d="M15 9h0"/><path d="M17.8 6.2L19 5"/><path d="m3 21 9-9"/><path d="M12.2 6.2 11 5"/></svg>
  ),
  play: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="10 8 16 12 10 16 10 8"/></svg>
  )
};

const FEATURES = [
  { icon: Icons.agentPipeline, title: "13 Specialized Agents", desc: "GPT-4o parses intent and plans edits with explicit Human-in-the-Loop (HITL) approval. Zero hallucination." },
  { icon: Icons.sceneDetection, title: "Auto Scene Detection", desc: "Upload raw footage and Whisper + GPT-4o text generation splits it into scenes perfectly synced." },
  { icon: Icons.contentDetection, title: "Content Detection", desc: "GPT-4o Vision auto-detects text, diagrams, logos in your video — dynamically replace them via chat." },
  { icon: Icons.pdfPipeline, title: "PDF → Video Pipeline", desc: "Upload a PDF, run the 4-stage HITL pipeline (sections → summaries → blueprints → visuals)." },
  { icon: Icons.narration, title: "AI Narration + TTS", desc: "Multimodal vision-aware narration script generation with OpenAI TTS voiceover and auto-subtitles." },
  { icon: Icons.export, title: "Dual Preview & Export", desc: "Instant CSS preview for real-time editing + MoviePy/FFmpeg for pixel-perfect H.264 MP4 export." },
];

const STATS = [
  { value: "25", label: "Edit Commands" },
  { value: "31", label: "API Endpoints" },
  { value: "13", label: "AI Agents" },
  { value: "4", label: "HITL Pipeline Stages" },
];

const HERO_PHRASES = [
  "natural language",
  "13 AI agents",
  "human-in-the-loop",
  "zero hallucination",
  "a single prompt",
];

const HERO_COLORS = [
  "text-emerald-500",
  "text-amber-500",
  "text-rose-500",
  "text-cyan-500",
  "text-violet-500",
];

const THEME_COLORS = [
  { text: "text-emerald-600", textHover: "group-hover:text-emerald-600", bgHover: "group-hover:bg-emerald-500", borderHover: "group-hover:border-emerald-400", borderHoverItem: "hover:border-emerald-400", shadowHover: "hover:shadow-emerald-500/40", groupShadow: "group-hover:shadow-emerald-500/40", iconBg: "bg-emerald-50", iconText: "text-emerald-500", iconBorder: "border-emerald-200", cardBorder: "border-emerald-100", cardShadow: "shadow-emerald-500/10", stepBg: "bg-emerald-50", stepBorder: "border-emerald-200", stepText: "text-emerald-600", stepRing: "border-emerald-400/40", stepLine: "bg-emerald-300" },
];

export default function UploadPage() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [projectName, setProjectName] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadStage, setUploadStage] = useState<"idle" | "uploading" | "processing" | "redirecting">("idle");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [heroIndex, setHeroIndex] = useState(0);
  const [heroFade, setHeroFade] = useState(true);

  useEffect(() => { setMounted(true); }, []);

  // Rotate hero phrases
  useEffect(() => {
    const interval = setInterval(() => {
      setHeroFade(false);
      setTimeout(() => {
        setHeroIndex((i) => (i + 1) % HERO_PHRASES.length);
        setHeroFade(true);
      }, 400);
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  const validateFile = (f: File) => {
    const ext = "." + f.name.split(".").pop()?.toLowerCase();
    if (!ACCEPTED.includes(ext)) return `Unsupported format. Accepted: ${ACCEPTED.join(", ")}`;
    if (f.size > MAX_MB * 1024 * 1024) return `File too large. Max ${MAX_MB}MB`;
    return null;
  };

  const handleFile = (f: File) => {
    const err = validateFile(f);
    if (err) { setError(err); return; }
    setError(null);
    setFile(f);
    if (!projectName) setProjectName(f.name.replace(/\.[^.]+$/, ""));
  };

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [projectName]);

  const handleStart = async () => {
    if (!file || loading) return;
    setLoading(true);
    setError(null);
    setUploadStage("uploading");
    setUploadProgress(0);

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress((p) => {
          if (p >= 90) { clearInterval(progressInterval); return 90; }
          const step = file.size < 10 * 1024 * 1024 ? 15 : file.size < 50 * 1024 * 1024 ? 8 : 3;
          return Math.min(p + step, 90);
        });
      }, 300);

      const res = await createProject(projectName || file.name, file);
      clearInterval(progressInterval);
      setUploadProgress(100);

      if (!res.success || !res.data?.project_id) {
        setError(res.error ?? "Failed to create project");
        setLoading(false);
        setUploadStage("idle");
        setUploadProgress(0);
        return;
      }

      setUploadStage("redirecting");
      router.push(`/editor/${res.data.project_id}`);
    } catch (e: unknown) {
      setError((e as Error).message);
      setLoading(false);
      setUploadStage("idle");
      setUploadProgress(0);
    }
  };

  return (
    <div className="h-screen overflow-y-auto text-stone-900 w-full relative">
      <style>{`
        @keyframes scroll-grid {
          0% { transform: translateY(0); }
          100% { transform: translateY(64px); }
        }
        @keyframes custom-float {
          0%, 100% { transform: translateY(0px) rotate(0deg) scale(1); }
          50% { transform: translateY(-40px) rotate(15deg) scale(1.1); }
        }
        @keyframes custom-float-reverse {
          0%, 100% { transform: translateY(0px) rotate(0deg) scale(1); }
          50% { transform: translateY(40px) rotate(-15deg) scale(1.1); }
        }
        @keyframes glow-pulse {
          0%, 100% { box-shadow: 0 0 15px rgba(16, 185, 129, 0.2); }
          50% { box-shadow: 0 0 30px rgba(16, 185, 129, 0.5); }
        }
        @keyframes float-subtle {
          0%, 100% { transform: translateY(0px) translateZ(0); }
          50% { transform: translateY(-8px) translateZ(0); }
        }
        @keyframes pulse-subtle {
          0%, 100% { opacity: 1; transform: scale(1) translateZ(0); }
          50% { opacity: 0.9; transform: scale(1.03) translateZ(0); }
        }
      `}</style>
      {/* Sleek Animated Background: Scrolling Grid + Colored Icons */}
      <div className="fixed inset-0 -z-10 bg-[#F9F8F6] overflow-hidden">
        {/* Animated Background Grid using pseudo-element technique for continuous scroll */}
        <div 
          className="absolute inset-[-100%] opacity-[0.08] pointer-events-none" 
          style={{ 
            backgroundImage: "repeating-linear-gradient(to right, #000 0, #000 1px, transparent 1px, transparent 64px), repeating-linear-gradient(to bottom, #000 0, #000 1px, transparent 1px, transparent 64px)",
            backgroundSize: "64px 64px",
            animation: "scroll-grid 5s linear infinite"
          }} 
        />
        
        {/* Floating Colored Icons */}
        <div className="absolute top-[20%] left-[10%] w-20 h-20 text-emerald-400/30 pointer-events-none" style={{ animation: 'custom-float 14s ease-in-out infinite' }}>
          {BackgroundIcons.clapper}
        </div>
        <div className="absolute top-[45%] right-[10%] w-28 h-28 text-teal-400/30 pointer-events-none" style={{ animation: 'custom-float-reverse 18s ease-in-out infinite' }}>
          {BackgroundIcons.film}
        </div>
        <div className="absolute top-[70%] left-[15%] w-24 h-24 text-emerald-400/30 pointer-events-none" style={{ animation: 'custom-float 15s ease-in-out infinite' }}>
          {BackgroundIcons.scissors}
        </div>
        <div className="absolute top-[15%] right-[25%] w-16 h-16 text-teal-400/30 pointer-events-none" style={{ animation: 'custom-float-reverse 12s ease-in-out infinite' }}>
          {BackgroundIcons.wand}
        </div>
        <div className="absolute top-[80%] right-[30%] w-20 h-20 text-emerald-400/30 pointer-events-none" style={{ animation: 'custom-float 20s ease-in-out infinite' }}>
          {BackgroundIcons.play}
        </div>
      </div>

      {/* Nav */}
      <header className="relative z-10 px-8 py-4 flex items-center justify-between border-b border-stone-200">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-stone-900 flex items-center justify-center shadow-sm">
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.069A1 1 0 0121 8.87v6.26a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </div>
          <span className="text-lg font-black tracking-tight text-stone-800">Story<span className="text-stone-500">Hack</span></span>
        </div>
      </header>

      {/* Hero */}
      <main className="relative z-10">
        <section className={`flex flex-col items-center text-center px-6 pt-20 pb-16 transition-all duration-1000 ${mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="inline-flex items-center gap-2 px-4 py-1.5 bg-white border border-stone-200 rounded-full mb-6 shadow-sm">
            <span className="w-2 h-2 bg-stone-800 rounded-full animate-pulse" />
            <span className="text-xs font-semibold text-stone-500">Powered by GPT-4o + MoviePy</span>
          </div>

          <h1 className="text-5xl sm:text-6xl lg:text-7xl font-black tracking-tight leading-[1.1] mb-6 max-w-3xl text-stone-900">
            Edit videos with
            <br />
            <span
              className={`inline-block font-extrabold transition-all duration-400 ${HERO_COLORS[heroIndex % HERO_COLORS.length]} ${heroFade ? "opacity-100 translate-y-0" : "opacity-0 translate-y-2"}`}
            >
              {HERO_PHRASES[heroIndex]}
            </span>
          </h1>

          <p className="text-lg text-stone-500 max-w-xl mb-10 leading-relaxed">
            Upload raw footage. Type what you want. AI agents craft the narrative,
            add effects, generate voiceovers, and export a polished video.
          </p>

          {/* Stats row */}
          <div className="flex items-center gap-8 mb-12">
            {STATS.map((s) => (
              <div key={s.label} className="text-center">
                <div className="text-2xl font-black text-stone-800">{s.value}</div>
                <div className="text-[10px] text-stone-400 font-medium uppercase tracking-wider mt-0.5">{s.label}</div>
              </div>
            ))}
          </div>
        </section>

        {/* Upload Section */}
        <section className={`flex flex-col items-center px-6 pb-16 transition-all duration-1000 delay-200 ${mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="w-full max-w-lg flex flex-col gap-4">
            {/* Drop zone */}
            <div
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              onClick={() => inputRef.current?.click()}
              className={`group relative w-full rounded-[2.5rem] border transition-all duration-300 cursor-pointer overflow-hidden
                          flex flex-col items-center justify-center gap-4 py-16 px-8 text-center bg-white/60 backdrop-blur-md shadow-[0_8px_30px_rgb(0,0,0,0.04)]
                          ${dragging
                            ? "border-emerald-500 bg-emerald-50/90 ring-4 ring-emerald-100 scale-[1.02]"
                            : file
                              ? "border-emerald-300 bg-emerald-50/40 shadow-[0_8px_30px_rgb(16,185,129,0.1)]"
                              : "border-stone-200/80 hover:border-emerald-300 hover:shadow-[0_20px_40px_rgb(16,185,129,0.08)] hover:bg-white/90 hover:-translate-y-1"
                          }`}
              style={(!file && !dragging) ? { animation: 'glow-pulse 4s ease-in-out infinite' } : {}}
            >
              <input
                ref={inputRef}
                type="file"
                accept={ACCEPTED.join(",")}
                className="hidden"
                onChange={(e) => { if (e.target.files?.[0]) handleFile(e.target.files[0]); }}
              />

              {file ? (
                <>
                  <div className="w-20 h-20 rounded-[1.5rem] bg-stone-900 flex items-center justify-center shadow-lg shadow-stone-300/50 group-hover:scale-105 transition-transform duration-300">
                    <svg className="w-10 h-10 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.069A1 1 0 0121 8.87v6.26a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                    </svg>
                  </div>
                  <div className="mt-2">
                    <p className="font-bold text-stone-800 text-lg leading-tight">{file.name}</p>
                    <p className="text-sm text-stone-500 mt-1">{(file.size / 1024 / 1024).toFixed(1)} MB</p>
                  </div>
                  <div className="flex gap-2 text-xs font-semibold text-emerald-700 bg-emerald-50 px-3 py-1.5 rounded-full mt-1 border border-emerald-200/50">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                    Ready for AI Magic
                  </div>
                  <p className="text-xs text-stone-400 mt-1 transition-opacity opacity-0 group-hover:opacity-100">Click to change file</p>
                </>
              ) : (
                <>
                  <div className="relative w-24 h-24 mb-4">
                    {/* Decorative elements behind the icon */}
                    <div className="absolute top-0 right-[-10px] w-12 h-12 rounded-full bg-emerald-200 mix-blend-multiply opacity-40 group-hover:scale-150 group-hover:bg-emerald-300 transition-all duration-700 delay-75" />
                    <div className="absolute bottom-[-10px] left-[-10px] w-14 h-14 rounded-full bg-teal-200 mix-blend-multiply opacity-40 group-hover:scale-150 group-hover:bg-teal-300 transition-all duration-700" />
                    <div className="absolute top-[30%] left-[-15px] w-10 h-10 rounded-full bg-emerald-200 mix-blend-multiply opacity-40 group-hover:scale-150 group-hover:bg-emerald-300 transition-all duration-700 delay-150" />
                    
                    {/* The Icon */}
                    <div className="absolute inset-0 m-auto w-16 h-16 rounded-[1.5rem] bg-white flex items-center justify-center border-2 border-white shadow-xl group-hover:shadow-2xl group-hover:border-emerald-100 group-hover:-translate-y-1 transition-all duration-500 z-10">
                      <svg className="w-8 h-8 text-emerald-500 group-hover:text-emerald-600 transition-colors duration-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M12 16.5V9.75m0 0l3 3m-3-3l-3 3M6.75 19.5a4.5 4.5 0 01-1.41-8.775 5.25 5.25 0 0110.233-2.33 3 3 0 013.758 3.848A3.752 3.752 0 0118 19.5H6.75z" />
                      </svg>
                    </div>
                  </div>
                  <div className="relative z-10 flex flex-col items-center">
                    <p className="font-extrabold text-stone-900 text-xl tracking-tight transition-colors duration-300 group-hover:text-emerald-900">Upload Media or PDF</p>
                    <p className="text-sm text-stone-500 mt-1.5 transition-colors duration-300 group-hover:text-stone-700">Drag and drop or click to browse files</p>
                  </div>
                  <div className="flex gap-2 mt-2">
                    <span className="px-3 py-1 rounded-full bg-stone-100/80 border border-stone-200/50 text-[11px] font-bold text-stone-500 uppercase tracking-widest">Video</span>
                    <span className="px-3 py-1 rounded-full bg-stone-100/80 border border-stone-200/50 text-[11px] font-bold text-stone-500 uppercase tracking-widest">PDF</span>
                  </div>
                  <p className="text-xs text-stone-300 mt-2">Max {MAX_MB}MB &middot; {ACCEPTED.join(", ").replace(/\./g, "").toUpperCase()}</p>
                </>
              )}
            </div>

            {/* Project name */}
            {file && (
              <div>
                <label className="block text-xs font-semibold text-stone-400 uppercase tracking-wide mb-1.5">
                  Project Name
                </label>
                <input
                  type="text"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="My Awesome Video"
                  className="w-full rounded-xl border border-stone-200 bg-white px-3.5 py-2.5 text-sm text-stone-800
                             placeholder-stone-300 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-400 shadow-sm"
                />
              </div>
            )}

            {/* Error */}
            {error && (
              <div className="flex items-center gap-2 text-sm text-red-600 bg-red-50 border border-red-200 rounded-xl px-4 py-3">
                <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                </svg>
                {error}
              </div>
            )}

            {/* CTA */}
            <button
              onClick={handleStart}
              disabled={!file || loading}
              className="w-full py-4 text-base text-white font-bold rounded-xl transition-all relative overflow-hidden
                         bg-stone-900 hover:bg-stone-800
                         disabled:opacity-40 disabled:cursor-not-allowed shadow-lg shadow-stone-300/50
                         flex flex-col items-center justify-center gap-1"
            >
              {loading ? (
                <>
                  <div className="flex items-center gap-2.5">
                    <span className="w-5 h-5 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                    {uploadStage === "uploading" && "Uploading video..."}
                    {uploadStage === "processing" && "Creating project..."}
                    {uploadStage === "redirecting" && "Opening editor..."}
                  </div>
                  {uploadStage === "uploading" && (
                    <div className="w-48 h-1 bg-white/20 rounded-full mt-1">
                      <div
                        className="h-full bg-white rounded-full transition-all duration-300 ease-out"
                        style={{ width: `${uploadProgress}%` }}
                      />
                    </div>
                  )}
                </>
              ) : (
                <div className="flex items-center gap-2.5">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  Start Editing with AI
                </div>
              )}
            </button>
          </div>
        </section>

        {/* Features Grid */}
        <section className={`px-6 pb-20 transition-all duration-1000 delay-500 ${mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"}`}>
          <div className="max-w-4xl mx-auto">
            <h2 className="text-center text-xs font-bold text-stone-400 uppercase tracking-[0.2em] mb-8">What StoryHack Can Do</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {FEATURES.map((f, i) => (
                <div 
                  key={f.title} 
                  className={`group p-6 rounded-2xl bg-white border ${THEME_COLORS[i % THEME_COLORS.length].cardBorder} shadow-lg ${THEME_COLORS[i % THEME_COLORS.length].cardShadow} hover:-translate-y-2 hover:shadow-2xl transition-all duration-300 ${THEME_COLORS[i % THEME_COLORS.length].borderHoverItem} ${THEME_COLORS[i % THEME_COLORS.length].shadowHover}`}
                  style={{ animation: `float-subtle ${4 + i}s ease-in-out infinite alternate` }}
                >
                  <div className={`w-12 h-12 rounded-xl border flex items-center justify-center mb-4 transition-all duration-300
                    ${THEME_COLORS[i % THEME_COLORS.length].iconBg}
                    ${THEME_COLORS[i % THEME_COLORS.length].iconBorder}
                    ${THEME_COLORS[i % THEME_COLORS.length].iconText}
                    group-hover:scale-110 group-hover:text-white 
                    ${THEME_COLORS[i % THEME_COLORS.length].bgHover} ${THEME_COLORS[i % THEME_COLORS.length].borderHover}`}>
                    {f.icon}
                  </div>
                  <h3 className={`text-base font-extrabold text-stone-900 mb-2 transition-colors duration-300 ${THEME_COLORS[i % THEME_COLORS.length].textHover}`}>{f.title}</h3>
                  <p className="text-xs text-stone-500 font-medium leading-relaxed">{f.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* How it works */}
        <section className="px-6 pb-20">
          <div className="max-w-3xl mx-auto">
            <h2 className="text-center text-xs font-bold text-stone-400 uppercase tracking-[0.2em] mb-10">How It Works</h2>
            <div className="flex flex-col sm:flex-row items-start gap-6">
              {[
                { step: "1", title: "Upload", desc: "Drop your raw video or PDF" },
                { step: "2", title: "Describe", desc: "Type edits in plain English" },
                { step: "3", title: "Review", desc: "Approve AI suggestions" },
                { step: "4", title: "Export", desc: "Download your polished video" },
              ].map((s, i) => (
                <div 
                  key={s.step} 
                  className="group flex-1 flex flex-col items-center text-center relative"
                  style={{ animation: `pulse-subtle ${3 + i}s ease-in-out infinite alternate` }}
                >
                  {/* Persistent colored ring that pulses slightly behind the icon */}
                  <div className={`absolute top-0 w-14 h-14 rounded-full border-2 scale-125 opacity-0 group-hover:opacity-100 group-hover:scale-150 transition-all duration-500 ${THEME_COLORS[i % THEME_COLORS.length].stepRing}`} />
                  
                  <div className={`relative z-10 w-14 h-14 rounded-full border-2 flex items-center justify-center text-lg font-black mb-4 shadow-lg transition-all duration-300
                    ${THEME_COLORS[i % THEME_COLORS.length].stepBg}
                    ${THEME_COLORS[i % THEME_COLORS.length].stepBorder}
                    ${THEME_COLORS[i % THEME_COLORS.length].stepText}
                    group-hover:text-white group-hover:scale-110
                    ${THEME_COLORS[i % THEME_COLORS.length].bgHover} ${THEME_COLORS[i % THEME_COLORS.length].borderHover} ${THEME_COLORS[i % THEME_COLORS.length].groupShadow}`}>
                    {s.step}
                  </div>
                  <h3 className={`text-base font-extrabold mb-1.5 group-hover:scale-105 transition-all duration-300 ${THEME_COLORS[i % THEME_COLORS.length].textHover} text-stone-800`}>{s.title}</h3>
                  <p className="text-xs font-medium text-stone-500">{s.desc}</p>
                  {i < 3 && <div className="hidden sm:block w-full h-[2px] bg-stone-100 mt-7 relative overflow-hidden rounded-full">
                      <div className={`absolute inset-0 translate-x-[-100%] group-hover:translate-x-0 transition-transform duration-700 ${THEME_COLORS[i % THEME_COLORS.length].stepLine}`} />
                  </div>}
                </div>
              ))}
            </div>
          </div>
        </section>

        <footer className="px-6 py-8 border-t border-stone-200 text-center">
          <p className="text-sm font-semibold text-stone-500">
            Made by Team VectorX
          </p>
        </footer>
      </main>
    </div>
  );
}
