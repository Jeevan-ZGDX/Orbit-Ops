"use client";

import { useEffect, useState } from "react";
import { fetchAudit, AuditResponse, AuditRecord } from "@/lib/api";
import {
  Database,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  Lock,
  Hash,
  Copy,
  Check,
  Code2,
  Filter,
  CheckCircle2,
} from "lucide-react";

export default function AuditPage() {
  const [auditData, setAuditData] = useState<AuditResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRecord, setSelectedRecord] = useState<AuditRecord | null>(null);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const [filterEntity, setFilterEntity] = useState<string>("ALL");

  useEffect(() => {
    loadAudit();
  }, []);

  const loadAudit = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetchAudit();
      setAuditData(res);
    } catch (err: any) {
      setError(err.message || "Failed to load audit records");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedHash(text);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  const filteredRecords = (auditData?.records || []).filter((r) => {
    if (filterEntity === "ALL") return true;
    return r.entity === filterEntity;
  });

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider">
            <Lock className="w-3.5 h-3.5 text-cyan-400" />
            <span>Cryptographic Proof-Of-Decision Ledger</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center space-x-3 mt-1">
            <span>Immutable Audit Trail (ADR-002)</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1 max-w-2xl">
            Strict append-only, SHA-256 hash-chained register. Every model release, dataset ingestion, and operator manoeuvre command is mathematically linked to the genesis block.
          </p>
        </div>

        <button
          onClick={loadAudit}
          disabled={loading}
          className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs font-bold text-slate-200 transition-colors shadow-sm"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Verify Cryptographic Chain</span>
        </button>
      </div>

      {/* Chain Verification Status Card */}
      {auditData && (
        <div
          className={`p-5 rounded-2xl border flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl backdrop-blur ${
            auditData.chain_verification.valid
              ? "bg-emerald-950/30 border-emerald-600/50 text-emerald-200 shadow-[0_0_30px_rgba(16,185,129,0.1)]"
              : "bg-rose-950/40 border-rose-600/60 text-rose-200 shadow-[0_0_30px_rgba(244,63,94,0.15)]"
          }`}
        >
          <div className="flex items-center space-x-4">
            {auditData.chain_verification.valid ? (
              <div className="p-3 rounded-xl bg-emerald-600/20 text-emerald-400">
                <ShieldCheck className="w-8 h-8" />
              </div>
            ) : (
              <div className="p-3 rounded-xl bg-rose-600/20 text-rose-400">
                <AlertTriangle className="w-8 h-8" />
              </div>
            )}
            <div>
              <div className="text-base font-black tracking-wide uppercase flex items-center space-x-2">
                <span>
                  {auditData.chain_verification.valid
                    ? "CRYPTOGRAPHIC HASH CHAIN INTEGRITY: 100% VERIFIED"
                    : "HASH CHAIN COMPROMISED / TAMPER DETECTED"}
                </span>
                {auditData.chain_verification.valid && (
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                )}
              </div>
              <div className="text-xs text-slate-300 mt-0.5">
                {auditData.chain_verification.valid
                  ? `All ${auditData.records.length} sequential blocks verified from Genesis (prev_hash="0"*64). Zero retro-modifications or payload deletions.`
                  : `Integrity fault at block #${auditData.chain_verification.broken_at_id}: ${auditData.chain_verification.reason}`}
              </div>
            </div>
          </div>

          <div className="text-right font-mono text-xs space-y-1 bg-slate-950/70 p-3 rounded-xl border border-slate-800">
            <div className="text-slate-400 text-[10px]">LATEST CHAIN HEAD:</div>
            <div className="text-cyan-400 font-bold text-[11px] truncate max-w-xs">
              {auditData.chain_verification.latest_hash}
            </div>
          </div>
        </div>
      )}

      {/* Filter Chips */}
      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center space-x-2">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-slate-400 font-mono">FILTER BY ENTITY:</span>
          <div className="flex items-center space-x-1.5">
            {["ALL", "OPERATOR_ACTION", "MODEL", "DATASET"].map((ent) => (
              <button
                key={ent}
                onClick={() => setFilterEntity(ent)}
                className={`px-3 py-1 rounded-lg font-mono font-bold transition-colors ${
                  filterEntity === ent
                    ? "bg-cyan-950 text-cyan-300 border border-cyan-700/80"
                    : "bg-slate-900 text-slate-400 hover:text-white border border-slate-800"
                }`}
              >
                {ent}
              </button>
            ))}
          </div>
        </div>

        <div className="text-slate-500 font-mono text-[11px]">
          Showing {filteredRecords.length} of {auditData?.records.length || 0} blocks
        </div>
      </div>

      {/* Ledger Block Cards */}
      <div className="space-y-3">
        {loading ? (
          <div className="py-24 text-center text-slate-400 space-y-3">
            <div className="w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin mx-auto"></div>
            <p className="text-xs font-mono">Verifying SHA-256 hash chain linkages...</p>
          </div>
        ) : filteredRecords.length === 0 ? (
          <div className="py-16 text-center text-slate-400 bg-slate-900 border border-slate-800 rounded-xl">
            <p className="text-sm font-semibold">No ledger entries match this entity filter.</p>
          </div>
        ) : (
          filteredRecords.map((r, idx) => (
            <div
              key={r.id}
              className="bg-slate-900/90 border border-slate-800/80 rounded-xl p-4 shadow-md hover:border-slate-700 transition-all backdrop-blur font-mono space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-2.5">
                <div className="flex items-center space-x-2.5">
                  <span className="w-6 h-6 rounded-md bg-cyan-950 border border-cyan-800 text-cyan-400 flex items-center justify-center text-xs font-bold">
                    #{r.id}
                  </span>
                  <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-slate-800 text-white border border-slate-700">
                    {r.entity}
                  </span>
                  <span className="text-cyan-400 font-bold text-xs">{r.event_type}</span>
                  <span className="text-slate-400 text-xs font-sans font-medium">({r.entity_id})</span>
                </div>

                <div className="flex items-center space-x-3 text-xs text-slate-400">
                  <span>{new Date(r.created_at).toISOString().replace("T", " ").replace("Z", " UTC")}</span>
                  <button
                    onClick={() => setSelectedRecord(selectedRecord?.id === r.id ? null : r)}
                    className="flex items-center space-x-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-cyan-300 text-xs transition-colors"
                  >
                    <Code2 className="w-3.5 h-3.5" />
                    <span>{selectedRecord?.id === r.id ? "Hide Payload" : "View Payload"}</span>
                  </button>
                </div>
              </div>

              {/* Hash Links */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 flex items-center justify-between">
                  <div className="truncate mr-2">
                    <span className="text-slate-500 font-bold block text-[10px]">PREV HASH:</span>
                    <span className="text-slate-400 truncate">{r.prev_hash}</span>
                  </div>
                  <button
                    onClick={() => handleCopy(r.prev_hash)}
                    className="p-1 hover:text-cyan-400 text-slate-500 transition-colors"
                    title="Copy Previous Hash"
                  >
                    {copiedHash === r.prev_hash ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                </div>

                <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 flex items-center justify-between">
                  <div className="truncate mr-2">
                    <span className="text-cyan-500 font-bold block text-[10px]">BLOCK HASH (SHA-256):</span>
                    <span className="text-cyan-300 font-bold truncate">{r.hash}</span>
                  </div>
                  <button
                    onClick={() => handleCopy(r.hash)}
                    className="p-1 hover:text-cyan-400 text-slate-500 transition-colors"
                    title="Copy Block Hash"
                  >
                    {copiedHash === r.hash ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>

              {/* Expandable JSON Payload Inspector */}
              {selectedRecord?.id === r.id && (
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs overflow-x-auto">
                  <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1 font-bold">
                    Canonical Payload Serialization:
                  </div>
                  <pre className="text-cyan-300 text-[11px] leading-relaxed">
                    {JSON.stringify(r.payload, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
