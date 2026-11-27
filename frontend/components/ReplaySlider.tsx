"use client";

import { CDMHistoryItem } from "@/lib/api";
import { Play, Pause, RotateCcw, ChevronLeft, ChevronRight, FastForward, Clock } from "lucide-react";
import { useState, useEffect } from "react";

interface ReplaySliderProps {
  cdms: CDMHistoryItem[];
  currentIndex: number;
  onIndexChange: (index: number) => void;
}

export default function ReplaySlider({ cdms, currentIndex, onIndexChange }: ReplaySliderProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(1);

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (isPlaying) {
      timer = setInterval(() => {
        onIndexChange(currentIndex < cdms.length - 1 ? currentIndex + 1 : 0);
      }, 1500 / speed);
    }
    return () => clearInterval(timer);
  }, [isPlaying, currentIndex, cdms.length, speed, onIndexChange]);

  const currentCdm = cdms[currentIndex];
  const isPreCutoff = currentCdm ? currentCdm.time_to_tca >= 2.0 : true;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-4 backdrop-blur">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2">
            <span className="text-xs font-mono font-bold text-white tracking-wider uppercase">
              Time Machine Replay
            </span>
            <span className="px-2.5 py-0.5 rounded text-xs font-mono font-bold bg-slate-800 text-cyan-400 border border-slate-700">
              Message {currentIndex + 1} / {cdms.length}
            </span>
          </div>

          {/* Cut-off Phase Badge */}
          <span
            className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
              isPreCutoff
                ? "bg-emerald-950/80 text-emerald-300 border-emerald-800"
                : "bg-amber-950/80 text-amber-300 border-amber-800"
            }`}
          >
            {isPreCutoff ? "PRE-CUTOFF (Decision Valid)" : "POST-CUTOFF (Evaluation Only)"}
          </span>
        </div>

        <div className="flex items-center space-x-2">
          {/* Step Back */}
          <button
            onClick={() => {
              setIsPlaying(false);
              onIndexChange(Math.max(0, currentIndex - 1));
            }}
            disabled={currentIndex === 0}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 transition-colors"
            title="Step Back"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>

          {/* Play / Pause */}
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all shadow-md ${
              isPlaying
                ? "bg-amber-600 hover:bg-amber-500 text-white shadow-amber-950"
                : "bg-cyan-600 hover:bg-cyan-500 text-white shadow-cyan-950"
            }`}
          >
            {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span>{isPlaying ? "Pause" : "Play Sequence"}</span>
          </button>

          {/* Step Forward */}
          <button
            onClick={() => {
              setIsPlaying(false);
              onIndexChange(Math.min(cdms.length - 1, currentIndex + 1));
            }}
            disabled={currentIndex === cdms.length - 1}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 transition-colors"
            title="Step Forward"
          >
            <ChevronRight className="w-4 h-4" />
          </button>

          {/* Speed Toggle */}
          <button
            onClick={() => setSpeed(speed === 1 ? 2 : 1)}
            className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-mono font-bold transition-colors"
          >
            {speed}x Speed
          </button>

          {/* Reset */}
          <button
            onClick={() => {
              setIsPlaying(false);
              onIndexChange(0);
            }}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors"
            title="Reset to Message 1"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Scrubber Range */}
      <div className="space-y-2 pt-1">
        <input
          type="range"
          min={0}
          max={Math.max(0, cdms.length - 1)}
          value={currentIndex}
          onChange={(e) => {
            setIsPlaying(false);
            onIndexChange(parseInt(e.target.value, 10));
          }}
          className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-cyan-400 focus:outline-none"
        />

        <div className="flex justify-between text-[11px] text-slate-400 font-mono">
          <span>First Track ({cdms[0]?.time_to_tca.toFixed(2)}d to TCA)</span>
          <span className="text-cyan-300 font-bold bg-slate-950 px-2.5 py-0.5 rounded border border-slate-800">
            As-of: {currentCdm ? new Date(currentCdm.creation_time).toISOString().replace("T", " ").replace("Z", " UTC") : ""} (TCA -{currentCdm?.time_to_tca.toFixed(2)}d)
          </span>
          <span>Final Track ({cdms[cdms.length - 1]?.time_to_tca.toFixed(2)}d)</span>
        </div>
      </div>
    </div>
  );
}
