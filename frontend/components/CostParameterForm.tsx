"use client";

import { useState } from "react";
import { Sliders, RotateCcw, Play, Zap, DollarSign, Fuel } from "lucide-react";

interface CostParameterFormProps {
  initialFuelCost: number;
  initialSatelliteValue: number;
  onSimulate: (params: { fuel_cost: number; satellite_value: number }) => void;
  loading?: boolean;
}

export default function CostParameterForm({
  initialFuelCost,
  initialSatelliteValue,
  onSimulate,
  loading,
}: CostParameterFormProps) {
  const [fuelCost, setFuelCost] = useState<number>(initialFuelCost);
  const [satelliteValue, setSatelliteValue] = useState<number>(initialSatelliteValue);

  const handleReset = () => {
    setFuelCost(initialFuelCost);
    setSatelliteValue(initialSatelliteValue);
    onSimulate({ fuel_cost: initialFuelCost, satellite_value: initialSatelliteValue });
  };

  const handlePreset = (fuel: number, sat: number) => {
    setFuelCost(fuel);
    setSatelliteValue(sat);
    onSimulate({ fuel_cost: fuel, satellite_value: sat });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSimulate({ fuel_cost: fuelCost, satellite_value: satelliteValue });
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5 backdrop-blur"
    >
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div>
          <div className="flex items-center space-x-2 text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider">
            <Sliders className="w-4 h-4 text-cyan-400" />
            <span>Interactive Policy Optimization Engine</span>
          </div>
          <h3 className="text-base font-bold text-white tracking-tight mt-0.5">
            What-If Cost Boundary & Sensitivity Sandbox
          </h3>
          <p className="text-xs text-slate-400">
            Dynamically adjust satellite replacement value and manoeuvre fuel penalty to evaluate decision tipping points.
          </p>
        </div>

        {/* Operational Presets */}
        <div className="flex items-center space-x-2 text-xs">
          <span className="text-slate-400 font-mono text-[11px]">PRESETS:</span>
          <button
            type="button"
            onClick={() => handlePreset(1.0, 1000.0)}
            className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-mono transition-colors"
          >
            Nominal LEO
          </button>
          <button
            type="button"
            onClick={() => handlePreset(5.0, 1000.0)}
            className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-300 font-mono transition-colors"
          >
            End-of-Life Fuel Scarcity
          </button>
          <button
            type="button"
            onClick={() => handlePreset(1.0, 10000.0)}
            className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-rose-300 font-mono transition-colors"
          >
            Flagship Asset ($10B)
          </button>
          <button
            type="button"
            onClick={handleReset}
            className="p-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white transition-colors"
            title="Reset Defaults"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Fuel Cost Slider */}
        <div className="space-y-2 bg-slate-950/60 p-4 rounded-xl border border-slate-800/80">
          <div className="flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-300 flex items-center space-x-1.5">
              <Fuel className="w-4 h-4 text-emerald-400" />
              <span>Fuel Manoeuvre Penalty (C_fuel)</span>
            </span>
            <span className="font-mono text-emerald-400 font-bold text-sm bg-slate-900 px-2 py-0.5 rounded border border-slate-800">
              {fuelCost.toFixed(2)} units
            </span>
          </div>
          <input
            type="range"
            min="0.1"
            max="15.0"
            step="0.1"
            value={fuelCost}
            onChange={(e) => setFuelCost(parseFloat(e.target.value))}
            className="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-emerald-400 focus:outline-none"
          />
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Higher values heavily penalize executing avoidance burns prematurely, increasing bias to WAIT for covariance shrinkage.
          </p>
        </div>

        {/* Satellite Replacement Value Slider */}
        <div className="space-y-2 bg-slate-950/60 p-4 rounded-xl border border-slate-800/80">
          <div className="flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-300 flex items-center space-x-1.5">
              <DollarSign className="w-4 h-4 text-rose-400" />
              <span>Spacecraft Asset Value (C_satellite)</span>
            </span>
            <span className="font-mono text-rose-400 font-bold text-sm bg-slate-900 px-2 py-0.5 rounded border border-slate-800">
              ${satelliteValue.toLocaleString()} M
            </span>
          </div>
          <input
            type="range"
            min="100"
            max="10000"
            step="100"
            value={satelliteValue}
            onChange={(e) => setSatelliteValue(parseFloat(e.target.value))}
            className="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-rose-400 focus:outline-none"
          />
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Monetary penalty assigned to catastrophic collision risk spikes. High values immediately trigger early protective manoeuvres.
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between pt-2">
        <span className="text-[11px] font-mono text-slate-500">
          Evaluated via formula: Cost(ACT) vs Cost(WAIT) = p_spike × (C_fuel + C_satellite)
        </span>
        <button
          type="submit"
          disabled={loading}
          className="flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 disabled:opacity-50 text-white font-bold text-xs transition-all shadow-lg shadow-cyan-950"
        >
          <Play className="w-3.5 h-3.5" />
          <span>{loading ? "Re-evaluating Policy..." : "Simulate Decision Boundary"}</span>
        </button>
      </div>
    </form>
  );
}
