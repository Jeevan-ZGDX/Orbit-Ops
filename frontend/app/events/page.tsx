"use client";

import { useEffect, useState, useMemo } from "react";
import Link from "next/link";
import { fetchEvents, EventSummary } from "@/lib/api";
import DataFreshnessBadge from "@/components/DataFreshnessBadge";
import {
  Satellite,
  Filter,
  ShieldAlert,
  ShieldCheck,
  AlertCircle,
  ArrowUpRight,
  Search,
  Flame,
  Radio,
  Sliders,
  Sparkles,
  TrendingUp,
} from "lucide-react";

function formatPc(log10Risk: number): { exp: string; log: string } {
  if (log10Risk <= -30) return { exp: "< 1e-30", log: "-30.00" };
  const val = Math.pow(10, log10Risk);
  return {
    exp: val >= 0.01 ? val.toFixed(3) : val.toExponential(2),
    log: log10Risk.toFixed(2),
  };
}

export default function EventsPage() {
  const [events, setEvents] = useState<EventSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Sorting
  const [filterRec, setFilterRec] = useState<string>("ALL");
  const [filterConf, setFilterConf] = useState<string>("ALL");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [sortBy, setSortBy] = useState<"urgency" | "risk" | "cdms">("urgency");

  useEffect(() => {
    loadEvents();
  }, [filterRec, filterConf]);

  const loadEvents = async () => {
    try {
      setLoading(true);
      setError(null);
      const params: any = { limit: 100 };
      if (filterRec !== "ALL") params.recommendation = filterRec;
      if (filterConf !== "ALL") params.confidence = filterConf;
      const data = await fetchEvents(params);
      setEvents(data);
    } catch (err: any) {
      setError(err.message || "Failed to load events");
    } finally {
      setLoading(false);
    }
  };

  const filteredEvents = useMemo(() => {
    let result = events.filter((ev) => {
      if (!searchQuery) return true;
      const q = searchQuery.toLowerCase();
      return (
        ev.event_id.toLowerCase().includes(q) ||
        ev.mission_id.toLowerCase().includes(q) ||
        ev.object_type.toLowerCase().includes(q)
      );
    });

    return result.sort((a, b) => {
      if (sortBy === "urgency") return a.hours_to_tca - b.hours_to_tca;
      if (sortBy === "risk") return b.latest_risk - a.latest_risk;
      if (sortBy === "cdms") return b.cdm_count - a.cdm_count;
      return 0;
    });
  }, [events, searchQuery, sortBy]);

  const totalAct = events.filter((e) => e.recommendation === "ACT").length;
  const totalWait = events.filter((e) => e.recommendation === "WAIT").length;
  const criticalCount = events.filter((e) => e.latest_risk >= -6.0).length;

  return (
    <div className="space-y-6">
      {/* Flight Operations Header & KPI Strip */}
      <div className="space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-xs font-mono text-cyan-400 uppercase tracking-widest">
              <Radio className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
              <span>Spaceflight Dynamics Triage Console</span>
            </div>
            <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-3 mt-1">
              <span>Orbital Conjunction Queue</span>
            </h1>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              Real-time radar & optical tracking telemetry from the ESA Kelvins operational catalog. Conjunctions ordered by Time of Closest Approach (TCA urgency) and evaluated by calibrated LightGBM decision support.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <Link
              href="/backtest"
              className="flex items-center space-x-2 px-3 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700/80 text-xs font-semibold text-slate-200 transition-colors"
            >
              <TrendingUp className="w-4 h-4 text-cyan-400" />
              <span>Model Benchmark (0.0315 Brier)</span>
            </Link>
          </div>
        </div>

        {/* KPI Summary Tiles */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="bg-slate-900/80 border border-slate-800/80 rounded-xl p-3.5 relative overflow-hidden group">
            <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Active Conjunctions</div>
            <div className="text-2xl font-black text-white font-mono mt-1">{events.length}</div>
            <div className="text-[10px] text-slate-500 mt-0.5">Monitored Spacecraft Fleet</div>
            <div className="absolute right-3 top-3 text-slate-800 group-hover:text-cyan-500/20 transition-colors">
              <Satellite className="w-8 h-8" />
            </div>
          </div>

          <div className="bg-rose-950/20 border border-rose-900/40 rounded-xl p-3.5 relative overflow-hidden group">
            <div className="text-[11px] font-semibold text-rose-300 uppercase tracking-wider flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping"></span>
              <span>Manoeuvre Advised (ACT)</span>
            </div>
            <div className="text-2xl font-black text-rose-400 font-mono mt-1">{totalAct}</div>
            <div className="text-[10px] text-rose-300/60 mt-0.5">Critical Collision Avoidance</div>
            <div className="absolute right-3 top-3 text-rose-900/20 group-hover:text-rose-500/20 transition-colors">
              <ShieldAlert className="w-8 h-8" />
            </div>
          </div>

          <div className="bg-cyan-950/20 border border-cyan-900/40 rounded-xl p-3.5 relative overflow-hidden group">
            <div className="text-[11px] font-semibold text-cyan-300 uppercase tracking-wider">Observation Holds (WAIT)</div>
            <div className="text-2xl font-black text-cyan-400 font-mono mt-1">{totalWait}</div>
            <div className="text-[10px] text-cyan-300/60 mt-0.5">Fuel Conserved • Tracking Refines</div>
            <div className="absolute right-3 top-3 text-cyan-900/20 group-hover:text-cyan-500/20 transition-colors">
              <ShieldCheck className="w-8 h-8" />
            </div>
          </div>

          <div className="bg-amber-950/20 border border-amber-900/40 rounded-xl p-3.5 relative overflow-hidden group">
            <div className="text-[11px] font-semibold text-amber-300 uppercase tracking-wider">Pc ≥ 10⁻⁶ Hazard Level</div>
            <div className="text-2xl font-black text-amber-400 font-mono mt-1">{criticalCount}</div>
            <div className="text-[10px] text-amber-300/60 mt-0.5">ESA Red Threshold Crossings</div>
            <div className="absolute right-3 top-3 text-amber-900/20 group-hover:text-amber-500/20 transition-colors">
              <Flame className="w-8 h-8" />
            </div>
          </div>
        </div>
      </div>

      {/* Filter & Search Toolbar */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4 shadow-lg backdrop-blur">
        <div className="flex items-center space-x-2 flex-1 min-w-[280px]">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search by Conjunction ID (e.g. ESA-432), Mission Target, or Object..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-slate-950/80 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 transition-colors"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Quick Filter Tabs */}
          <div className="flex items-center rounded-lg bg-slate-950 p-1 border border-slate-800 text-xs font-semibold">
            <button
              onClick={() => setFilterRec("ALL")}
              className={`px-3 py-1 rounded-md transition-all ${
                filterRec === "ALL" ? "bg-slate-800 text-white shadow-sm" : "text-slate-400 hover:text-white"
              }`}
            >
              All Events
            </button>
            <button
              onClick={() => setFilterRec("ACT")}
              className={`px-3 py-1 rounded-md flex items-center space-x-1 transition-all ${
                filterRec === "ACT"
                  ? "bg-rose-950 text-rose-300 border border-rose-800/80 shadow-sm"
                  : "text-slate-400 hover:text-rose-400"
              }`}
            >
              <ShieldAlert className="w-3 h-3" />
              <span>ACT ({totalAct})</span>
            </button>
            <button
              onClick={() => setFilterRec("WAIT")}
              className={`px-3 py-1 rounded-md flex items-center space-x-1 transition-all ${
                filterRec === "WAIT"
                  ? "bg-cyan-950 text-cyan-300 border border-cyan-800/80 shadow-sm"
                  : "text-slate-400 hover:text-cyan-400"
              }`}
            >
              <ShieldCheck className="w-3 h-3" />
              <span>WAIT ({totalWait})</span>
            </button>
          </div>

          {/* Sort Selector */}
          <div className="flex items-center space-x-1.5 text-xs text-slate-400">
            <span>Sort:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-xs text-white focus:outline-none focus:border-cyan-400"
            >
              <option value="urgency">Urgency (Hours to TCA)</option>
              <option value="risk">Collision Probability (Highest)</option>
              <option value="cdms">CDM History Count</option>
            </select>
          </div>
        </div>
      </div>

      {/* Flight Operations Table */}
      <div className="bg-slate-900/90 border border-slate-800/90 rounded-xl overflow-hidden shadow-2xl backdrop-blur">
        {loading ? (
          <div className="py-24 text-center text-slate-400 space-y-3">
            <div className="w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin mx-auto"></div>
            <p className="text-xs font-mono">Streaming orbital telemetry & computing Wait-or-Act policies...</p>
          </div>
        ) : error ? (
          <div className="py-16 text-center text-slate-300 space-y-3 px-4">
            <AlertCircle className="w-10 h-10 text-rose-500 mx-auto" />
            <div className="text-sm font-bold text-white">Backend Telemetry Service Unavailable</div>
            <p className="text-xs text-slate-400 max-w-md mx-auto">{error}</p>
            <button
              onClick={loadEvents}
              className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold text-xs transition-colors"
            >
              Retry Telemetry Ingestion
            </button>
          </div>
        ) : filteredEvents.length === 0 ? (
          <div className="py-16 text-center text-slate-400 space-y-1">
            <p className="text-sm font-semibold text-slate-300">No conjunction events match filter criteria.</p>
            <p className="text-xs text-slate-500">Try broadening your search query or reset filters.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/90 border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="py-3 px-4">Conjunction ID</th>
                  <th className="py-3 px-4">Spacecraft Target</th>
                  <th className="py-3 px-4">Secondary Object</th>
                  <th className="py-3 px-4">TCA Urgency</th>
                  <th className="py-3 px-4">Collision Prob (Pc)</th>
                  <th className="py-3 px-4">Recommendation</th>
                  <th className="py-3 px-4">Confidence</th>
                  <th className="py-3 px-4">Telemetry Freshness</th>
                  <th className="py-3 px-4 text-right">Flight Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {filteredEvents.map((ev) => {
                  const isAct = ev.recommendation === "ACT";
                  const { exp, log } = formatPc(ev.latest_risk);
                  const isUrgent = ev.hours_to_tca < 24.0;
                  const isMediumUrgent = ev.hours_to_tca >= 24.0 && ev.hours_to_tca < 48.0;

                  return (
                    <tr
                      key={ev.event_id}
                      className="hover:bg-slate-800/40 transition-colors group"
                    >
                      <td className="py-3.5 px-4 font-bold text-cyan-400">
                        <Link href={`/events/${ev.event_id}`} className="hover:underline flex items-center space-x-1.5">
                          <span className="font-mono text-sm">{ev.event_id}</span>
                          <ArrowUpRight className="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity text-cyan-300" />
                        </Link>
                      </td>
                      <td className="py-3.5 px-4 font-sans font-medium text-slate-200">
                        <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-300 text-[11px] font-mono">
                          {ev.mission_id}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-sans">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold border ${
                            ev.object_type === "DEBRIS"
                              ? "bg-amber-950/60 text-amber-300 border-amber-800/60"
                              : ev.object_type === "PAYLOAD"
                              ? "bg-blue-950/60 text-blue-300 border-blue-800/60"
                              : "bg-slate-800/60 text-slate-300 border-slate-700/60"
                          }`}
                        >
                          {ev.object_type}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex items-center space-x-2">
                          <span
                            className={`font-bold ${
                              isUrgent ? "text-rose-400" : isMediumUrgent ? "text-amber-400" : "text-cyan-400"
                            }`}
                          >
                            {ev.hours_to_tca.toFixed(1)}h
                          </span>
                          <span className="text-[10px] text-slate-500 font-sans">
                            ({(ev.hours_to_tca / 24).toFixed(1)}d)
                          </span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex flex-col">
                          <span
                            className={`font-bold font-mono ${
                              ev.latest_risk >= -6.0 ? "text-rose-400 font-extrabold" : "text-slate-300"
                            }`}
                          >
                            {exp}
                          </span>
                          <span className="text-[10px] text-slate-500">
                            log₁₀ {log}
                          </span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4 font-sans">
                        <span
                          className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-lg text-xs font-bold border shadow-sm ${
                            isAct
                              ? "bg-rose-950/90 text-rose-200 border-rose-600/80 shadow-[0_0_12px_rgba(244,63,94,0.2)]"
                              : "bg-cyan-950/90 text-cyan-200 border-cyan-600/80 shadow-[0_0_12px_rgba(56,189,248,0.15)]"
                          }`}
                        >
                          {isAct ? (
                            <ShieldAlert className="w-3.5 h-3.5 text-rose-400 animate-pulse" />
                          ) : (
                            <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
                          )}
                          <span>{ev.recommendation}</span>
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-sans">
                        <span
                          className={`text-xs font-semibold ${
                            ev.confidence === "High"
                              ? "text-emerald-400"
                              : ev.confidence === "Medium"
                              ? "text-blue-400"
                              : "text-slate-400"
                          }`}
                        >
                          {ev.confidence}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-sans">
                        <DataFreshnessBadge
                          lastCdmAt={new Date(Date.now() - ev.data_freshness_hours * 3600000).toISOString()}
                          isStale={ev.is_stale}
                        />
                      </td>
                      <td className="py-3.5 px-4 text-right font-sans">
                        <div className="flex items-center justify-end space-x-2">
                          <Link
                            href={`/events/${ev.event_id}/what-if`}
                            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-cyan-300 transition-colors"
                            title="Open What-If Cost Simulator"
                          >
                            <Sliders className="w-3.5 h-3.5" />
                          </Link>
                          <Link
                            href={`/events/${ev.event_id}`}
                            className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-cyan-600/20 hover:bg-cyan-600 text-cyan-300 hover:text-white border border-cyan-500/30 text-xs font-semibold transition-all shadow-sm"
                          >
                            <span>Analyze</span>
                            <ArrowUpRight className="w-3.5 h-3.5" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
