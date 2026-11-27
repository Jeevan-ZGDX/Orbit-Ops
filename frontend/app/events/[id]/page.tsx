"use client";

import { useEffect, useState, use } from "react";
import Link from "next/link";
import {
  fetchEventHistory,
  fetchRecommendation,
  EventHistory,
  Recommendation,
} from "@/lib/api";
import DecisionCard from "@/components/DecisionCard";
import RiskHistoryChart from "@/components/RiskHistoryChart";
import ReplaySlider from "@/components/ReplaySlider";
import ActionBar from "@/components/ActionBar";
import {
  ArrowLeft,
  Sliders,
  AlertCircle,
  Satellite,
  Compass,
  Crosshair,
  Gauge,
  Radio,
  Clock,
} from "lucide-react";

export default function EventDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const eventId = resolvedParams.id;

  const [history, setHistory] = useState<EventHistory | null>(null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [currentCdmIndex, setCurrentCdmIndex] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [recLoading, setRecLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadEventData();
  }, [eventId]);

  const loadEventData = async () => {
    try {
      setLoading(true);
      setError(null);
      const hist = await fetchEventHistory(eventId);
      setHistory(hist);
      const lastIdx = Math.max(0, hist.cdms.length - 1);
      setCurrentCdmIndex(lastIdx);

      // Load initial recommendation
      const rec = await fetchRecommendation(eventId, hist.cdms[lastIdx]?.creation_time);
      setRecommendation(rec);
    } catch (err: any) {
      setError(err.message || "Failed to load event data");
    } finally {
      setLoading(false);
    }
  };

  const handleIndexChange = async (newIdx: number) => {
    if (!history || !history.cdms[newIdx]) return;
    setCurrentCdmIndex(newIdx);
    const selectedCdm = history.cdms[newIdx];

    try {
      setRecLoading(true);
      const rec = await fetchRecommendation(eventId, selectedCdm.creation_time);
      setRecommendation(rec);
    } catch (err: any) {
      console.error("Failed to fetch recommendation at index", err);
    } finally {
      setRecLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="py-24 text-center space-y-3">
        <div className="w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin mx-auto"></div>
        <p className="text-xs font-mono text-slate-400">Loading orbital telemetry & conjunction sequence for {eventId}...</p>
      </div>
    );
  }

  if (error || !history) {
    return (
      <div className="py-20 text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-rose-500 mx-auto" />
        <h2 className="text-lg font-bold text-slate-200">Event Not Found in Catalog</h2>
        <p className="text-xs text-slate-400">{error || "Unable to retrieve event telemetry."}</p>
        <Link
          href="/events"
          className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-800 text-cyan-400 text-xs font-semibold hover:bg-slate-700 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Return to Conjunction Queue</span>
        </Link>
      </div>
    );
  }

  const latestCdm = history.cdms[currentCdmIndex] || history.cdms[history.cdms.length - 1];

  return (
    <div className="space-y-6">
      {/* Navigation & Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center space-x-4">
          <Link
            href="/events"
            className="p-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 transition-colors shadow-sm"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center space-x-3">
              <h1 className="text-2xl font-black text-white tracking-tight font-mono">{eventId}</h1>
              <span className="px-2.5 py-0.5 rounded text-xs font-mono font-bold bg-slate-800 text-cyan-400 border border-slate-700">
                {history.cdms.length} Updates Ingested
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Conjunction orbital plane telemetry, radar covariance refinement, and decision support directive.
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <Link
            href={`/events/${eventId}/what-if`}
            className="flex items-center space-x-2 px-4 py-2.5 rounded-xl bg-slate-800/90 hover:bg-slate-700 border border-cyan-500/30 text-xs font-bold text-cyan-300 transition-all shadow-md hover:shadow-cyan-950"
          >
            <Sliders className="w-4 h-4 text-cyan-400" />
            <span>Launch What-If Sandbox</span>
          </Link>
        </div>
      </div>

      {/* Spacecraft Telemetry HUD Strip */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">TCA UTC Epoch</div>
          <div className="text-xs font-bold text-white font-mono mt-1 truncate">
            {new Date(history.tca).toISOString().replace("T", " ").replace("Z", " UTC")}
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Time to TCA</div>
          <div className="text-base font-black text-amber-400 font-mono mt-0.5">
            {latestCdm?.time_to_tca.toFixed(2)} days
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Miss Distance</div>
          <div className="text-base font-black text-emerald-400 font-mono mt-0.5">
            {(latestCdm?.miss_distance / 1000).toFixed(2)} km
            <span className="text-[10px] text-slate-500 font-normal ml-1">
              ({latestCdm?.miss_distance.toFixed(0)}m)
            </span>
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Relative Velocity</div>
          <div className="text-base font-black text-slate-200 font-mono mt-0.5">
            {(latestCdm?.relative_speed / 1000).toFixed(2)} km/s
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-3 col-span-2 md:col-span-1">
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Current Collision Risk</div>
          <div
            className={`text-base font-black font-mono mt-0.5 ${
              latestCdm?.risk >= history.danger_threshold ? "text-rose-400" : "text-cyan-400"
            }`}
          >
            log₁₀ {latestCdm?.risk.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Main Decision Directive Card */}
      {recommendation && <DecisionCard recommendation={recommendation} />}

      {/* Scrubbing & Time Machine Replay */}
      <ReplaySlider
        cdms={history.cdms}
        currentIndex={currentCdmIndex}
        onIndexChange={handleIndexChange}
      />

      {/* Dual-Axis Collision Risk & Miss Distance Chart */}
      <RiskHistoryChart
        cdms={history.cdms}
        dangerThreshold={history.danger_threshold}
        cutoffDays={history.cutoff_days}
        asOfIndex={currentCdmIndex}
      />

      {/* Operator Action Bar & Audit Sign-Off */}
      <ActionBar
        eventId={eventId}
        recommendationId={`rec_${eventId}`}
        currentRecommendation={recommendation?.recommendation || "WAIT"}
        onActionRecorded={() => handleIndexChange(currentCdmIndex)}
      />

      {/* Sequential CDM Chronology Table */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl overflow-hidden shadow-xl p-5 space-y-3 backdrop-blur font-mono">
        <div className="flex items-center justify-between pb-2 border-b border-slate-800">
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide font-sans">
              Conjunction Data Message (CDM) Sequence Log
            </h3>
            <p className="text-[11px] text-slate-400 font-sans">
              Click any pass to instantly evaluate recommendation as-of that specific radar track.
            </p>
          </div>
          <span className="text-[10px] text-cyan-400 font-bold bg-cyan-950 px-2.5 py-1 rounded border border-cyan-800">
            {history.cdms.length} Passes Recorded
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/90 border-b border-slate-800 text-slate-400 text-[10px] uppercase font-sans">
              <tr>
                <th className="py-2.5 px-3">Pass #</th>
                <th className="py-2.5 px-3">CDM ID</th>
                <th className="py-2.5 px-3">Creation Time (UTC)</th>
                <th className="py-2.5 px-3">Time to TCA (days)</th>
                <th className="py-2.5 px-3">Miss Distance (km)</th>
                <th className="py-2.5 px-3">Relative Speed</th>
                <th className="py-2.5 px-3">Risk log₁₀(Pc)</th>
                <th className="py-2.5 px-3">Phase Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-xs">
              {history.cdms.map((c, i) => {
                const isSelected = i === currentCdmIndex;
                const isPreCutoff = c.time_to_tca >= history.cutoff_days;
                return (
                  <tr
                    key={c.cdm_id}
                    className={`transition-colors cursor-pointer ${
                      isSelected
                        ? "bg-cyan-950/60 border-l-4 border-cyan-400"
                        : "hover:bg-slate-800/40"
                    }`}
                    onClick={() => handleIndexChange(i)}
                  >
                    <td className="py-2.5 px-3 text-slate-400">#{i + 1}</td>
                    <td className="py-2.5 px-3 font-bold text-cyan-400">{c.cdm_id}</td>
                    <td className="py-2.5 px-3 text-slate-300 font-sans">
                      {new Date(c.creation_time).toISOString().replace("T", " ").replace("Z", " UTC")}
                    </td>
                    <td className="py-2.5 px-3 text-slate-200">{c.time_to_tca.toFixed(3)}d</td>
                    <td className="py-2.5 px-3 text-emerald-400 font-bold">
                      {(c.miss_distance / 1000).toFixed(2)} km
                    </td>
                    <td className="py-2.5 px-3 text-slate-300">{(c.relative_speed / 1000).toFixed(2)} km/s</td>
                    <td className="py-2.5 px-3">
                      <span
                        className={
                          c.risk >= history.danger_threshold ? "text-rose-400 font-bold" : "text-cyan-300"
                        }
                      >
                        {c.risk.toFixed(4)}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-sans">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          isPreCutoff
                            ? "bg-emerald-950 text-emerald-300 border border-emerald-800"
                            : "bg-slate-800 text-slate-400"
                        }`}
                      >
                        {isPreCutoff ? "PRE-CUTOFF" : "POST-CUTOFF"}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
