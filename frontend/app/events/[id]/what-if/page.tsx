"use client";

import { useEffect, useState, use } from "react";
import Link from "next/link";
import {
  fetchRecommendation,
  simulateRecommendation,
  Recommendation,
} from "@/lib/api";
import CostParameterForm from "@/components/CostParameterForm";
import DecisionCard from "@/components/DecisionCard";
import { ArrowLeft, Sliders, Scale, Sparkles, ArrowRight } from "lucide-react";

export default function WhatIfPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const eventId = resolvedParams.id;

  const [savedRec, setSavedRec] = useState<Recommendation | null>(null);
  const [simulatedRec, setSimulatedRec] = useState<Recommendation | null>(null);
  const [loading, setLoading] = useState(true);
  const [simLoading, setSimLoading] = useState(false);

  useEffect(() => {
    loadBaseRecommendation();
  }, [eventId]);

  const loadBaseRecommendation = async () => {
    try {
      setLoading(true);
      const rec = await fetchRecommendation(eventId);
      setSavedRec(rec);
      setSimulatedRec(rec);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulate = async (params: { fuel_cost: number; satellite_value: number }) => {
    try {
      setSimLoading(true);
      const sim = await simulateRecommendation(eventId, params);
      setSimulatedRec(sim);
    } catch (err) {
      console.error("Simulation failed", err);
    } finally {
      setSimLoading(false);
    }
  };

  const hasDecisionFlipped =
    savedRec && simulatedRec && savedRec.recommendation !== simulatedRec.recommendation;

  return (
    <div className="space-y-6">
      {/* Navigation & Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center space-x-4">
          <Link
            href={`/events/${eventId}`}
            className="p-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 transition-colors shadow-sm"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-2xl font-black text-white tracking-tight flex items-center space-x-2">
                <span>What-If Policy Sandbox</span>
                <span className="text-cyan-400 font-mono">({eventId})</span>
              </h1>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Simulate decision boundary shifts under varying propellant penalties and asset replacement values.
            </p>
          </div>
        </div>

        {hasDecisionFlipped && (
          <div className="flex items-center space-x-2 px-3 py-1.5 rounded-xl bg-amber-950/80 border border-amber-600 text-amber-200 text-xs font-bold animate-pulse">
            <Sparkles className="w-4 h-4 text-amber-400" />
            <span>POLICY SHIFT DETECTED: {savedRec?.recommendation} → {simulatedRec?.recommendation}</span>
          </div>
        )}
      </div>

      {/* Simulator Control Form */}
      <CostParameterForm
        initialFuelCost={1.0}
        initialSatelliteValue={1000.0}
        onSimulate={handleSimulate}
        loading={simLoading}
      />

      {/* Side-by-Side Comparison */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-200 font-mono tracking-wider uppercase flex items-center space-x-2">
            <Scale className="w-4 h-4 text-cyan-400" />
            <span>Comparative Directive Matrix</span>
          </h3>
          <span className="text-xs text-slate-400">
            Current Baseline vs Modified Cost Scenario
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="space-y-2">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-400 uppercase tracking-wider font-mono">
              <span className="w-2 h-2 rounded-full bg-slate-500"></span>
              <span>1. Active Flight Control Baseline</span>
            </div>
            {savedRec && <DecisionCard recommendation={savedRec} />}
          </div>

          <div className="space-y-2">
            <div className="flex items-center space-x-2 text-xs font-bold text-cyan-400 uppercase tracking-wider font-mono">
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping"></span>
              <span>2. Simulated Policy Outcome</span>
            </div>
            {simulatedRec && <DecisionCard recommendation={simulatedRec} />}
          </div>
        </div>
      </div>
    </div>
  );
}
