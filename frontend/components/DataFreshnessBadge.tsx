"use client";

import { Clock, AlertTriangle } from "lucide-react";

interface DataFreshnessBadgeProps {
  lastCdmAt: string;
  isStale?: boolean;
}

export default function DataFreshnessBadge({ lastCdmAt, isStale }: DataFreshnessBadgeProps) {
  const lastDate = new Date(lastCdmAt);
  const diffHours = Math.max(0, (Date.now() - lastDate.getTime()) / 3600000);

  let badgeColor = "bg-emerald-950 text-emerald-400 border-emerald-800";
  let statusText = "Fresh";

  if (isStale || diffHours > 12) {
    badgeColor = "bg-rose-950 text-rose-400 border-rose-800 animate-pulse";
    statusText = "Stale (>12h)";
  } else if (diffHours > 6) {
    badgeColor = "bg-amber-950 text-amber-400 border-amber-800";
    statusText = "Aging (>6h)";
  }

  return (
    <div
      className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-md text-xs font-medium border ${badgeColor}`}
      title={`Last message received at ${lastDate.toUTCString()}`}
    >
      {isStale || diffHours > 12 ? (
        <AlertTriangle className="w-3.5 h-3.5" />
      ) : (
        <Clock className="w-3.5 h-3.5" />
      )}
      <span>{statusText}</span>
      <span className="opacity-60 text-[10px]">({diffHours.toFixed(1)}h ago)</span>
    </div>
  );
}
