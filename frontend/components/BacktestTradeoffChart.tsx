"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface BacktestTradeoffChartProps {
  tradeoffCurve: Array<{
    threshold: number;
    missed_dangerous: number;
    unnecessary_manoeuvres: number;
    fuel_spent: number;
  }>;
}

export default function BacktestTradeoffChart({ tradeoffCurve }: BacktestTradeoffChartProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wide">
            Operational Safety vs Fuel Burn Trade-off Curve
          </h3>
          <p className="text-xs text-slate-400">
            Unnecessary Manoeuvres (False Positives) vs Missed Dangerous Events (False Negatives)
          </p>
        </div>
        <div className="flex items-center space-x-4 text-xs">
          <div className="flex items-center space-x-1.5">
            <span className="w-3 h-0.5 bg-rose-400 inline-block"></span>
            <span className="text-rose-400">Missed Dangerous Events (FN)</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="w-3 h-0.5 bg-amber-400 inline-block"></span>
            <span className="text-amber-400">Unnecessary Burns (FP)</span>
          </div>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={tradeoffCurve} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="threshold"
              type="number"
              domain={[0.1, 0.9]}
              stroke="#64748b"
              fontSize={11}
              label={{
                value: "Maneuver Decision Threshold (P_danger)",
                position: "insideBottom",
                offset: -10,
                fill: "#94a3b8",
                fontSize: 11,
              }}
            />
            <YAxis
              stroke="#64748b"
              fontSize={11}
              label={{
                value: "Number of Events",
                angle: -90,
                position: "insideLeft",
                fill: "#94a3b8",
                fontSize: 11,
              }}
            />
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const d = payload[0].payload;
                  return (
                    <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs shadow-xl space-y-1">
                      <div className="font-bold text-cyan-400">Threshold: {d.threshold}</div>
                      <div className="text-rose-400 font-mono">
                        Missed Dangerous: {d.missed_dangerous}
                      </div>
                      <div className="text-amber-400 font-mono">
                        Unnecessary Burns: {d.unnecessary_manoeuvres}
                      </div>
                      <div className="text-emerald-400 font-mono">
                        Fuel Expended: {d.fuel_spent.toFixed(1)} units
                      </div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Line
              type="monotone"
              dataKey="missed_dangerous"
              stroke="#fb7185"
              strokeWidth={2.5}
              name="Missed Dangerous"
              dot={{ fill: "#e11d48", r: 4 }}
            />
            <Line
              type="monotone"
              dataKey="unnecessary_manoeuvres"
              stroke="#fbbf24"
              strokeWidth={2.5}
              name="Unnecessary Manoeuvres"
              dot={{ fill: "#d97706", r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
