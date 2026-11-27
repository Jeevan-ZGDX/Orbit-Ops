"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldAlert, BarChart3, Database, Satellite, Clock, Radio, Activity } from "lucide-react";
import { useEffect, useState } from "react";

export default function Navbar() {
  const pathname = usePathname();
  const [utcTime, setUtcTime] = useState<string>("");
  const [julianDate, setJulianDate] = useState<string>("");

  useEffect(() => {
    const update = () => {
      const now = new Date();
      setUtcTime(now.toISOString().replace("T", " ").replace("Z", " UTC"));
      // Simple Julian Day approximation for space telemetry display
      const jd = (now.getTime() / 86400000 + 2440587.5).toFixed(2);
      setJulianDate(`JD ${jd}`);
    };
    update();
    const interval = setInterval(update, 1000);
    return () => clearInterval(interval);
  }, []);

  const links = [
    { href: "/events", label: "Triage Queue", icon: Satellite, badge: "1,822" },
    { href: "/backtest", label: "Model Backtest", icon: BarChart3, badge: "LGBM" },
    { href: "/audit", label: "Audit Ledger", icon: Database, badge: "SHA-256" },
  ];

  return (
    <header className="border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        <div className="flex items-center space-x-6">
          <Link href="/events" className="flex items-center space-x-3 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-600/10 border border-cyan-500/40 flex items-center justify-center text-cyan-400 group-hover:border-cyan-400 group-hover:shadow-[0_0_15px_rgba(56,189,248,0.3)] transition-all">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-extrabold text-lg text-white tracking-wider">ManeuverGate</span>
                <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-cyan-950/80 text-cyan-400 border border-cyan-700/60 font-mono">
                  SW-5
                </span>
                <span className="hidden md:inline-flex px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-950/60 text-emerald-400 border border-emerald-800/60 items-center space-x-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                  <span>ESA Telemetry Active</span>
                </span>
              </div>
              <p className="text-[11px] text-slate-400 leading-none mt-0.5">
                Satellite Collision Avoidance Decision Support
              </p>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center space-x-1 pl-4 border-l border-slate-800/80">
            {links.map(({ href, label, icon: Icon, badge }) => {
              const active = pathname.startsWith(href);
              return (
                <Link
                  key={href}
                  href={href}
                  className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg text-xs font-semibold transition-all ${
                    active
                      ? "bg-slate-800/90 text-cyan-400 border border-cyan-500/30 shadow-inner"
                      : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/80"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{label}</span>
                  {badge && (
                    <span
                      className={`text-[10px] px-1.5 py-0.2 rounded font-mono ${
                        active ? "bg-cyan-950 text-cyan-300 border border-cyan-800" : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center space-x-3">
          {/* Telemetry Clock HUD */}
          <div className="hidden sm:flex flex-col items-end px-3 py-1 rounded-lg bg-slate-900/90 border border-slate-800 font-mono text-xs">
            <div className="flex items-center space-x-1.5 text-cyan-400 font-bold tracking-wider">
              <Clock className="w-3.5 h-3.5" />
              <span>{utcTime || "UTC CLOCK"}</span>
            </div>
            <span className="text-[10px] text-slate-400">{julianDate}</span>
          </div>

          {/* Operational Status Indicator */}
          <div className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800">
            <Activity className="w-4 h-4 text-emerald-400" />
            <div className="flex flex-col">
              <span className="text-[10px] text-slate-400 leading-tight">FLEET STATUS</span>
              <span className="text-xs font-bold text-emerald-400 leading-tight">NOMINAL</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
