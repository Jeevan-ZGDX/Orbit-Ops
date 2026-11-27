"use client";

import { Recommendation } from "@/lib/api";
import DataFreshnessBadge from "./DataFreshnessBadge";
import {
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  Fuel,
  ArrowRight,
  Gauge,
  Info,
  Scale,
  Zap,
  Activity,
} from "lucide-react";

interface DecisionCardProps {
  recommendation: Recommendation;
}

export default function DecisionCard({ recommendation }: DecisionCardProps) {
  const isDataUnavailable = recommendation.recommendation === "DATA_UNAVAILABLE";
  const isAct = recommendation.recommendation === "ACT";
  const isWait = recommendation.recommendation === "WAIT";

  const costAct = recommendation.cost_act ?? 1.0;
  const costWait = recommendation.cost_wait ?? 1.0;
  const totalCost = Math.max(0.001, costAct + costWait);
  const actRatio = (costAct / totalCost) * 100;
  const waitRatio = (costWait / totalCost) * 100;

  return (
    <div
      className={`border rounded-2xl p-6 shadow-2xl relative overflow-hidden transition-all duration-300 ${
        isAct
          ? "bg-gradient-to-b from-rose-950/40 via-slate-900/90 to-slate-950 border-rose-600/50 shadow-[0_0_40px_rgba(244,63,94,0.15)]"
          : isWait
          ? "bg-gradient-to-b from-cyan-950/40 via-slate-900/90 to-slate-950 border-cyan-500/40 shadow-[0_0_40px_rgba(56,189,248,0.12)]"
          : "bg-slate-900/90 border-amber-600/50"
      }`}
    >
      {/* Background Ambience Glow */}
      <div
        className={`absolute -top-24 -right-24 w-80 h-80 rounded-full blur-3xl opacity-20 pointer-events-none ${
          isAct ? "bg-rose-500" : isWait ? "bg-cyan-400" : "bg-amber-400"
        }`}
      />

      {/* Header Line: Recommendation + Confidence + Telemetry Freshness */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-6 border-b border-slate-800/80">
        <div className="flex items-center space-x-4">
          {isDataUnavailable ? (
            <div className="flex items-center space-x-3 px-5 py-3 rounded-xl bg-amber-950/90 border border-amber-500 text-amber-200">
              <AlertTriangle className="w-7 h-7 text-amber-400 animate-bounce" />
              <div>
                <div className="text-base font-black tracking-wider uppercase">Data Stale / Unavailable</div>
                <div className="text-xs text-amber-300/80">Safety override active — no recommendation possible</div>
              </div>
            </div>
          ) : isAct ? (
            <div className="flex items-center space-x-3.5 px-5 py-3 rounded-xl bg-rose-950/90 border-2 border-rose-500 text-rose-100 shadow-[0_0_20px_rgba(244,63,94,0.3)]">
              <div className="p-2 rounded-lg bg-rose-600/30 text-rose-300">
                <ShieldAlert className="w-7 h-7 text-rose-400 animate-pulse" />
              </div>
              <div>
                <div className="text-xs font-mono font-bold text-rose-400 tracking-widest uppercase">
                  Flight Dynamics Directive
                </div>
                <div className="text-2xl font-black tracking-tight text-white flex items-center space-x-2">
                  <span>RECOMMEND: ACT NOW</span>
                </div>
                <div className="text-xs text-rose-300/90 font-medium">
                  Authorise collision avoidance manoeuvre burn before deadline
                </div>
              </div>
            </div>
          ) : (
            <div className="flex items-center space-x-3.5 px-5 py-3 rounded-xl bg-cyan-950/90 border-2 border-cyan-500 text-cyan-100 shadow-[0_0_20px_rgba(56,189,248,0.2)]">
              <div className="p-2 rounded-lg bg-cyan-600/30 text-cyan-300">
                <ShieldCheck className="w-7 h-7 text-cyan-400" />
              </div>
              <div>
                <div className="text-xs font-mono font-bold text-cyan-400 tracking-widest uppercase">
                  Flight Dynamics Directive
                </div>
                <div className="text-2xl font-black tracking-tight text-white flex items-center space-x-2">
                  <span>RECOMMEND: WAIT</span>
                </div>
                <div className="text-xs text-cyan-300/90 font-medium">
                  Hold orbit • Expect covariance shrinkage on next tracking pass
                </div>
              </div>
            </div>
          )}

          {/* Confidence Badge */}
          {!isDataUnavailable && (
            <div className="flex flex-col">
              <span className="text-[10px] uppercase font-bold text-slate-400 font-mono">Model Confidence</span>
              <span
                className={`inline-flex items-center px-3 py-1 rounded-lg text-xs font-bold border mt-0.5 ${
                  recommendation.confidence === "High"
                    ? "bg-emerald-950/90 text-emerald-300 border-emerald-700/80 shadow-[0_0_10px_rgba(16,185,129,0.2)]"
                    : recommendation.confidence === "Medium"
                    ? "bg-blue-950/90 text-blue-300 border-blue-700/80"
                    : "bg-slate-800 text-slate-300 border-slate-700"
                }`}
              >
                {recommendation.confidence} Confidence Tier
              </span>
            </div>
          )}
        </div>

        {/* Telemetry Freshness */}
        <div className="flex flex-col items-end">
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mb-1">
            Telemetry Freshness
          </span>
          <DataFreshnessBadge
            lastCdmAt={recommendation.last_cdm_at}
            isStale={isDataUnavailable}
          />
        </div>
      </div>

      {/* Main Body Grid */}
      {isDataUnavailable ? (
        <div className="py-10 text-center space-y-3">
          <AlertTriangle className="w-12 h-12 text-amber-500 mx-auto" />
          <h3 className="text-base font-bold text-slate-200">
            Observation Cadence Stale Threshold Exceeded (&gt;12h)
          </h3>
          <p className="text-xs text-slate-400 max-w-lg mx-auto">
            The latest conjunction data message for this event is older than the configured 12-hour freshness threshold.
            To prevent dangerous outdated commands, decision support is temporarily suspended until fresh tracking data is received.
          </p>
        </div>
      ) : (
        <div className="py-6 space-y-6">
          {/* Top 3 Diagnostic Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Expected Fuel Preserved */}
            <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4 relative overflow-hidden">
              <div className="flex items-center justify-between text-slate-400 text-xs font-semibold mb-1">
                <span className="flex items-center space-x-1.5">
                  <Fuel className="w-4 h-4 text-emerald-400" />
                  <span>Expected Fuel Preserved</span>
                </span>
                <span className="text-[10px] text-emerald-400 font-mono font-bold">SAVING</span>
              </div>
              <div className="text-3xl font-black text-emerald-400 font-mono mt-1">
                +{recommendation.expected_saving_fuel.toFixed(2)}{" "}
                <span className="text-xs font-sans font-normal text-slate-400">fuel units</span>
              </div>
              <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">
                Avoids premature propellant expenditure if warning disperses harmlessly before commitment deadline.
              </p>
            </div>

            {/* Risk Accepted by Waiting */}
            <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4 relative overflow-hidden">
              <div className="flex items-center justify-between text-slate-400 text-xs font-semibold mb-1">
                <span className="flex items-center space-x-1.5">
                  <Gauge className="w-4 h-4 text-amber-400" />
                  <span>Spike Risk Exposure</span>
                </span>
                <span className="text-[10px] text-amber-400 font-mono font-bold">p_spike</span>
              </div>
              <div className="text-3xl font-black text-amber-400 font-mono mt-1">
                {(recommendation.risk_accepted * 100).toFixed(2)}%
              </div>
              <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">
                Empirical probability of risk spiking across dangerous threshold before the 2.0-day commitment deadline.
              </p>
            </div>

            {/* Next CDM Cadence Window */}
            <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4 relative overflow-hidden">
              <div className="flex items-center justify-between text-slate-400 text-xs font-semibold mb-1">
                <span className="flex items-center space-x-1.5">
                  <Activity className="w-4 h-4 text-cyan-400" />
                  <span>Next Tracking Pass (ETA)</span>
                </span>
                <span className="text-[10px] text-cyan-400 font-mono font-bold">RADAR/OPTICAL</span>
              </div>
              <div className="text-sm font-bold text-white font-mono mt-2">
                {recommendation.next_cdm_eta
                  ? new Date(recommendation.next_cdm_eta).toUTCString().replace("GMT", "UTC")
                  : "Within ~6.0 hours"}
              </div>
              <p className="text-[11px] text-slate-400 mt-2 leading-relaxed">
                Ground station radar pass observation and orbit determination processing window.
              </p>
            </div>
          </div>

          {/* Expected Cost Breakdown Bar (Cost_ACT vs Cost_WAIT) */}
          <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-4 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <div className="flex items-center space-x-2 font-semibold text-slate-200">
                <Scale className="w-4 h-4 text-cyan-400" />
                <span>Wait-or-Act Cost Balance Formulation (StarForge SW-5 ADR-001)</span>
              </div>
              <div className="text-slate-400 font-mono text-[11px]">
                Cost(ACT): <span className="text-rose-400 font-bold">{costAct.toFixed(3)}</span> vs Cost(WAIT):{" "}
                <span className="text-cyan-400 font-bold">{costWait.toFixed(3)}</span>
              </div>
            </div>

            {/* Visual Ratio Bar */}
            <div className="w-full h-3 rounded-full bg-slate-800 overflow-hidden flex">
              <div
                style={{ width: `${actRatio}%` }}
                className="bg-rose-600 transition-all duration-500"
                title={`Cost of Acting: ${costAct.toFixed(3)}`}
              />
              <div
                style={{ width: `${waitRatio}%` }}
                className="bg-cyan-500 transition-all duration-500"
                title={`Cost of Waiting: ${costWait.toFixed(3)}`}
              />
            </div>

            <div className="flex justify-between text-[11px] text-slate-400 font-mono">
              <span className="text-rose-400 font-semibold">
                Cost(ACT) = C_fuel + (1 - p_now) × C_burn = {costAct.toFixed(3)}
              </span>
              <span className="text-cyan-400 font-semibold">
                Cost(WAIT) = p_spike × (C_fuel + C_loss) = {costWait.toFixed(3)}
              </span>
            </div>
          </div>

          {/* Feature Drivers & Applied Rules */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Explainable AI Driver Attributions */}
            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4 space-y-2.5">
              <div className="flex items-center space-x-1.5 text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
                <Zap className="w-3.5 h-3.5 text-cyan-400" />
                <span>Feature Driver Attributions (XAI)</span>
              </div>
              <div className="space-y-2 pt-1">
                {recommendation.drivers.map((d, i) => {
                  const pct = Math.round(d.contribution * 100);
                  return (
                    <div key={i} className="space-y-1">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-slate-300 font-sans">{d.feature.replace(/_/g, " ")}</span>
                        <span className="text-cyan-400 font-bold">{pct}%</span>
                      </div>
                      <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                        <div
                          style={{ width: `${Math.min(100, Math.max(5, pct))}%` }}
                          className="h-full bg-cyan-400 rounded-full transition-all"
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Applied Safety Rules & Overrides */}
            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4 space-y-2.5">
              <div className="flex items-center space-x-1.5 text-xs font-bold text-slate-300 uppercase tracking-wider font-mono">
                <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                <span>Applied Decision Rules & Safety Constraints</span>
              </div>
              <div className="space-y-2 pt-1">
                {recommendation.reason_codes.map((code, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-xs flex items-start space-x-2"
                  >
                    <span className="px-1.5 py-0.5 rounded bg-cyan-950 border border-cyan-800 text-cyan-400 font-mono text-[10px] font-bold">
                      {code}
                    </span>
                    <span className="text-slate-300 text-[11px] leading-snug">
                      {code === "OVERRIDE_HIGH_RISK"
                        ? "Collision probability exceeds 0.50. Automatic safety override triggered to force ACT."
                        : code === "COST_MINIMIZATION_ACT"
                        ? "Expected cost of waiting exceeds expected cost of executing avoidance manoeuvre."
                        : code === "COST_MINIMIZATION_WAIT"
                        ? "Expected fuel savings justify waiting for next tracking radar update."
                        : code === "DEADLINE_BEFORE_NEXT_CDM"
                        ? "Decision commitment deadline occurs before next observation message."
                        : code}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Mandatory Operator Disclaimer Notice */}
      <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 flex items-start space-x-3 text-xs text-slate-400">
        <Info className="w-4 h-4 text-cyan-400 flex-shrink-0 mt-0.5" />
        <div className="leading-relaxed">
          <span className="font-bold text-slate-300">Operational Principle (SW-5 Section 1.4): </span>
          {recommendation.disclaimer ||
            "ManeuverGate is decision support. A certified human flight dynamics officer makes and logs every final spacecraft manoeuvre decision."}
        </div>
      </div>
    </div>
  );
}
