import type { Metadata } from "next";
import "./globals.css";
import Navbar from "@/components/Navbar";

export const metadata: Metadata = {
  title: "ManeuverGate | Satellite Collision Avoidance Decision Support",
  description: "Wait-or-Act decision-support engine for orbital conjunctions (StarForge SW-5)",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-slate-950 text-slate-100 min-h-screen flex flex-col antialiased">
        <Navbar />
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>
        <footer className="border-t border-slate-900 bg-slate-950 py-4 text-center text-xs text-slate-500">
          ManeuverGate • StarForge Hackathon SW-5 • Decision Support System for Satellite Flight Operations
        </footer>
      </body>
    </html>
  );
}
