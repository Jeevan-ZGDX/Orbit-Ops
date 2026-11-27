"use client";

import { useState } from "react";
import { recordAction } from "@/lib/api";
import { ShieldCheck, ShieldAlert, CheckCircle2, UserCheck, Lock, AlertTriangle, Send } from "lucide-react";

interface ActionBarProps {
  eventId: string;
  recommendationId?: string;
  currentRecommendation: string;
  onActionRecorded?: () => void;
}

export default function ActionBar({
  eventId,
  recommendationId,
  currentRecommendation,
  onActionRecorded,
}: ActionBarProps) {
  const [selectedAction, setSelectedAction] = useState<"ACT" | "WAIT" | "OVERRIDE" | null>(null);
  const [operatorId, setOperatorId] = useState<string>("FDO-LEO-01");
  const [reason, setReason] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleSubmit = async (action: "ACT" | "WAIT" | "OVERRIDE") => {
    if (action === "OVERRIDE" && (!reason || reason.trim().length < 5)) {
      setErrorMsg("A detailed operational reason is mandatory when overriding the system recommendation.");
      return;
    }

    try {
      setLoading(true);
      setErrorMsg(null);
      await recordAction(eventId, {
        action,
        recommendation_id: recommendationId,
        expected_recommendation: currentRecommendation,
        reason: action === "OVERRIDE" ? `[${operatorId}] ${reason}` : `[${operatorId}] Concurred with decision support`,
      });

      setSuccessMsg(`Decision ${action} recorded by ${operatorId} and appended to SHA-256 hash-chain audit ledger.`);
      setSelectedAction(null);
      setReason("");
      if (onActionRecorded) onActionRecorded();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to record operator action.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4 backdrop-blur">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div>
          <div className="flex items-center space-x-2 text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider">
            <UserCheck className="w-4 h-4 text-cyan-400" />
            <span>Human-In-The-Loop Flight Control</span>
          </div>
          <h3 className="text-base font-bold text-white tracking-tight mt-0.5">
            Operator Authorisation & Cryptographic Audit
          </h3>
          <p className="text-xs text-slate-400">
            Confirm decision support directive or log procedural flight override into the immutable audit trail (ADR-002).
          </p>
        </div>

        {/* Operator Badge Identifier */}
        <div className="flex items-center space-x-2 bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800 text-xs">
          <span className="text-slate-400 font-mono">CALLSIGN:</span>
          <input
            type="text"
            value={operatorId}
            onChange={(e) => setOperatorId(e.target.value.toUpperCase())}
            className="bg-slate-900 border border-slate-700 rounded px-2 py-0.5 text-xs font-mono font-bold text-cyan-300 w-28 text-center uppercase focus:outline-none focus:border-cyan-400"
          />
        </div>
      </div>

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/80 border border-emerald-700/80 text-xs text-emerald-200 flex items-center space-x-2.5">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
          <span className="font-medium">{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-rose-950/80 border border-rose-700/80 text-xs text-rose-200 flex items-center space-x-2.5">
          <AlertTriangle className="w-5 h-5 text-rose-400 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button
          disabled={loading}
          onClick={() => handleSubmit("ACT")}
          className="flex items-center space-x-2 px-5 py-3 rounded-xl bg-gradient-to-r from-rose-700 to-rose-600 hover:from-rose-600 hover:to-rose-500 disabled:opacity-50 text-white font-bold text-xs transition-all shadow-lg shadow-rose-950 hover:shadow-rose-900/50"
        >
          <ShieldAlert className="w-4 h-4" />
          <span>Authorize Manoeuvre Burn (ACT)</span>
        </button>

        <button
          disabled={loading}
          onClick={() => handleSubmit("WAIT")}
          className="flex items-center space-x-2 px-5 py-3 rounded-xl bg-gradient-to-r from-cyan-700 to-cyan-600 hover:from-cyan-600 hover:to-cyan-500 disabled:opacity-50 text-white font-bold text-xs transition-all shadow-lg shadow-cyan-950 hover:shadow-cyan-900/50"
        >
          <ShieldCheck className="w-4 h-4" />
          <span>Confirm Hold (WAIT)</span>
        </button>

        <button
          disabled={loading}
          onClick={() => setSelectedAction(selectedAction === "OVERRIDE" ? null : "OVERRIDE")}
          className={`flex items-center space-x-2 px-4 py-3 rounded-xl border font-bold text-xs transition-all ${
            selectedAction === "OVERRIDE"
              ? "bg-amber-600 text-white border-amber-500 shadow-lg shadow-amber-950"
              : "bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700"
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          <span>Log Procedural Override</span>
        </button>
      </div>

      {/* Override Reason Box */}
      {selectedAction === "OVERRIDE" && (
        <div className="p-4 rounded-xl bg-slate-950 border border-amber-600/60 space-y-3">
          <div className="flex items-center space-x-2 text-xs font-bold text-amber-300">
            <Lock className="w-4 h-4 text-amber-400" />
            <span>Procedural Override Reason (Required for Append-Only Audit Chain)</span>
          </div>
          <textarea
            rows={2}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. Ground station confirms secondary track geometry resolving safely; delaying burn until pass 5."
            className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-400"
          />
          <div className="flex justify-end space-x-2">
            <button
              onClick={() => setSelectedAction(null)}
              className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-400 text-xs hover:text-white"
            >
              Cancel
            </button>
            <button
              disabled={loading || !reason.trim()}
              onClick={() => handleSubmit("OVERRIDE")}
              className="flex items-center space-x-1.5 px-4 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-bold disabled:opacity-50 transition-colors"
            >
              <Send className="w-3.5 h-3.5" />
              <span>Commit Override to Audit Ledger</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
