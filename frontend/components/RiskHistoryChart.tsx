"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import { CDMHistoryItem } from "@/lib/api";
import { Activity, ShieldAlert, Crosshair, Compass } from "lucide-react";

interface RiskHistoryChartProps {
  cdms: CDMHistoryItem[];
  dangerThreshold: number;
  cutoffDays: number;
  asOfIndex?: number;
}

export default function RiskHistoryChart({
  cdms,
  dangerThreshold,
  cutoffDays,
  asOfIndex,
}: RiskHistoryChartProps) {
  const chartData = cdms.map((c, idx) => ({
    timeToTca: parseFloat(c.time_to_tca.toFixed(3)),
    risk: parseFloat(c.risk.toFixed(2)),
    missDistanceKm: parseFloat((c.miss_distance / 1000).toFixed(2)),
    missDistanceM: c.miss_distance,
    speedKmS: parseFloat((c.relative_speed / 1000).toFixed(2)),
    cdmId: c.cdm_id,
    dateStr: new Date(c.creation_time).toISOString().replace("T", " ").replace("Z", " UTC"),
    isCurrentReplay: idx === asOfIndex,
    index: idx + 1,
  }));

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur space-y-4">
      {/* Header and Legend */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div>
          <div className="flex items-center space-x-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider">
            <Activity className="w-4 h-4 text-cyan-400" />
            <span>Telemetry Multi-Pass Trajectory</span>
          </div>
          <h3 className="text-base font-bold text-white tracking-tight mt-0.5">
            Collision Risk & Miss Distance Evolution
          </h3>
          <p className="text-xs text-slate-400">
            Evolution of collision probability log₁₀(Pc) and physical miss distance (km) across successive radar/optical updates approaching TCA.
          </p>
        </div>

        {/* Legend Pills */}
        <div className="flex flex-wrap items-center gap-3 text-xs font-mono">
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-slate-950 border border-slate-800">
            <span className="w-3 h-1 bg-cyan-400 rounded-full"></span>
            <span className="text-slate-300">Risk log₁₀(Pc)</span>
          </div>
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-slate-950 border border-slate-800">
            <span className="w-3 h-1 bg-emerald-400 rounded-full"></span>
            <span className="text-slate-300">Miss Distance (km)</span>
          </div>
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-rose-950/60 border border-rose-800 text-rose-300">
            <span className="w-3 h-0.5 bg-rose-500 border-b border-dashed"></span>
            <span>Threshold ({dangerThreshold} Pc)</span>
          </div>
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-amber-950/60 border border-amber-800 text-amber-300">
            <span className="w-3 h-0.5 bg-amber-400 border-b border-dashed"></span>
            <span>Cut-Off ({cutoffDays}d)</span>
          </div>
        </div>
      </div>

      {/* Chart Canvas */}
      <div className="h-80 w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 15, right: 35, left: 10, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="timeToTca"
              type="number"
              domain={["dataMax", "dataMin"]}
              reversed
              stroke="#64748b"
              fontSize={11}
              tickFormatter={(v) => `${v.toFixed(1)}d`}
              label={{
                value: "Time to Closest Approach (TCA) in Days [Approaching ->]",
                position: "insideBottom",
                offset: -12,
                fill: "#94a3b8",
                fontSize: 11,
              }}
            />
            {/* Left Y Axis: log10 Risk */}
            <YAxis
              yAxisId="left"
              stroke="#38bdf8"
              domain={[-30, 0]}
              fontSize={11}
              label={{
                value: "Collision Risk log₁₀(Pc)",
                angle: -90,
                position: "insideLeft",
                fill: "#38bdf8",
                fontSize: 11,
              }}
            />
            {/* Right Y Axis: Miss Distance in km */}
            <YAxis
              yAxisId="right"
              orientation="right"
              stroke="#34d399"
              fontSize={11}
              tickFormatter={(v) => `${v} km`}
              label={{
                value: "Miss Distance (km)",
                angle: 90,
                position: "insideRight",
                fill: "#34d399",
                fontSize: 11,
              }}
            />
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const d = payload[0].payload;
                  return (
                    <div className="bg-slate-950/95 border border-slate-700/80 rounded-xl p-3.5 text-xs shadow-2xl space-y-2 backdrop-blur font-mono min-w-[240px]">
                      <div className="flex items-center justify-between border-b border-slate-800 pb-1.5">
                        <span className="font-bold text-cyan-400">{d.cdmId}</span>
                        <span className="px-1.5 py-0.2 rounded bg-slate-800 text-[10px] text-slate-300">
                          Pass #{d.index}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400">{d.dateStr}</div>
                      <div className="space-y-1 text-slate-200">
                        <div className="flex justify-between">
                          <span className="text-slate-400 font-sans">Collision Risk:</span>
                          <span className={d.risk >= dangerThreshold ? "text-rose-400 font-bold" : "text-cyan-400 font-bold"}>
                            log₁₀ {d.risk}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400 font-sans">Miss Distance:</span>
                          <span className="text-emerald-400 font-bold">{d.missDistanceKm} km ({d.missDistanceM.toFixed(0)} m)</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400 font-sans">Relative Velocity:</span>
                          <span className="text-slate-300">{d.speedKmS} km/s</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400 font-sans">Days to TCA:</span>
                          <span className="text-amber-400 font-bold">{d.timeToTca}d</span>
                        </div>
                      </div>
                    </div>
                  );
                }
                return null;
              }}
            />
            {/* Danger Threshold Line */}
            <ReferenceLine
              yAxisId="left"
              y={dangerThreshold}
              stroke="#f43f5e"
              strokeDasharray="4 4"
              strokeWidth={2}
            />
            {/* 2-Day Cutoff Line */}
            <ReferenceLine
              x={cutoffDays}
              stroke="#fbbf24"
              strokeDasharray="4 4"
              strokeWidth={2}
            />
            {/* Risk Line */}
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="risk"
              stroke="#38bdf8"
              strokeWidth={3}
              dot={{ fill: "#0369a1", r: 4 }}
              activeDot={{ r: 7, fill: "#38bdf8", stroke: "#ffffff", strokeWidth: 2 }}
            />
            {/* Miss Distance Line */}
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="missDistanceKm"
              stroke="#34d399"
              strokeWidth={2}
              strokeDasharray="3 3"
              dot={{ fill: "#059669", r: 3 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
