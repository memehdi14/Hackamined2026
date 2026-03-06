"use client";
import { useState, useRef } from "react";

interface ChatInputProps {
  onSubmit: (message: string) => Promise<void>;
  isProcessing?: boolean;
  placeholder?: string;
  hasMessages?: boolean;
}

const EXAMPLES = [
  "Make the intro text larger",
  "Replace background with abstract pattern",
  "Trim 2 seconds from the end",
  "Add dramatic fade transition",
];

export default function ChatInput({ onSubmit, isProcessing, placeholder, hasMessages }: ChatInputProps) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = async () => {
    const msg = value.trim();
    if (!msg || isProcessing) return;
    setValue("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";
    await onSubmit(msg);
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const autoResize = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  };

  return (
    <div className="px-3 py-2">
      {/* Example chips — only shown when empty and no prior messages */}
      {!value && !isProcessing && !hasMessages && (
        <div className="flex flex-wrap gap-1 mb-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => { setValue(ex); textareaRef.current?.focus(); }}
              className="text-[10px] text-stone-500 bg-stone-100 hover:bg-stone-200
                         rounded-md px-2 py-0.5 transition-colors font-medium"
            >
              {ex}
            </button>
          ))}
        </div>
      )}

      {/* Input row */}
      <div className={`flex items-end gap-2 rounded-xl border ${
        isProcessing ? "border-stone-200 bg-stone-50" : "border-stone-300 bg-white focus-within:border-stone-400 focus-within:ring-1 focus-within:ring-stone-200"
      } transition-all px-3 py-1.5`}>
        {/* AI icon */}
        <div className="shrink-0 pb-0.5">
          <svg className={`w-3.5 h-3.5 ${isProcessing ? "text-amber-500 animate-pulse" : "text-stone-400"}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
          </svg>
        </div>

        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          disabled={isProcessing}
          onChange={(e) => { setValue(e.target.value); autoResize(); }}
          onKeyDown={handleKey}
          placeholder={placeholder ?? "Describe an edit... (e.g. 'Make the title bigger')"}
          className="flex-1 resize-none bg-transparent text-sm text-stone-800 placeholder-stone-400
                     focus:outline-none disabled:text-stone-400 py-0.5"
          style={{ minHeight: "22px" }}
        />

        {/* Send button */}
        <button
          onClick={handleSubmit}
          disabled={!value.trim() || isProcessing}
          className="shrink-0 w-7 h-7 flex items-center justify-center rounded-lg bg-stone-900
                     text-white hover:bg-stone-800 disabled:opacity-20 disabled:cursor-not-allowed transition-all active:scale-95"
        >
          {isProcessing ? (
            <span className="w-3 h-3 border-2 border-white/40 border-t-white rounded-full animate-spin" />
          ) : (
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 19V5m0 0l-7 7m7-7l7 7" />
            </svg>
          )}
        </button>
      </div>
    </div>
  );
}
