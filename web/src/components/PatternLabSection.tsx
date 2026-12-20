"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { AlertOctagon, GitBranch, Network, Search } from "lucide-react";
import type { AssocRule, MisRule } from "@/lib/types";

interface FunnelRow {
  split: string;
  "3_fall_cases": number;
  day4_rise_pct: number;
  day4_fall_pct: number;
  day4_flat_pct: number;
}

interface Props {
  selectedSymbol: string;
  comovement: AssocRule[];
  predictive: AssocRule[];
  misRules: MisRule[];
  transition: { labels: string[]; matrix: number[][] };
  funnel: FunnelRow[];
  threeGrams: Array<{ sequence: string; count: number; window_support: number }>;
}

export default function PatternLabSection({
  selectedSymbol,
  comovement,
  predictive,
  misRules,
  transition,
  funnel,
  threeGrams,
}: Props) {
  const [tab, setTab] = useState<"comove" | "predict" | "mis" | "seq">("mis");
  const [query, setQuery] = useState("");

  const q = query.trim().toLowerCase();

  return (
    <section id="patterns" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.12 }}
        transition={{ duration: 0.45 }}
        className="glass-panel rounded-3xl p-6 sm:p-8"
      >
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 mb-6">
          <div>
            <span className="text-[11px] font-mono uppercase tracking-widest text-emerald-400">
              Modules M2, M3 &amp; M4 · Labs 3–7 Pattern Mining
            </span>
            <h2 className="text-2xl font-bold text-white flex items-center gap-2 mt-1">
              <Network className="w-6 h-6 text-emerald-400" />
              PSX Pattern Lab: Co-Movement, Rare Crashes &amp; Sequences
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(
              [
                ["mis", "Crash Warning (MIS)", AlertOctagon],
                ["predict", "Next-Day Rules (M2)", GitBranch],
                ["comove", "Co-Movement (M2)", Network],
                ["seq", "Sequences (M4)", GitBranch],
              ] as const
            ).map(([key, label, Icon]) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-medium transition cursor-pointer ${
                  tab === key
                    ? "bg-emerald-500 text-black font-semibold shadow-lg shadow-emerald-500/20"
                    : "bg-white/5 text-slate-300 hover:bg-white/10"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {label}
              </button>
            ))}
          </div>
        </div>

        {tab !== "seq" && (
          <div className="flex flex-wrap items-center gap-2 mb-4">
            <div className="relative flex-1 min-w-[240px] max-w-sm">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Filter by ticker or sector (e.g. OGDC, HUBC, SecBanks)..."
                className="w-full bg-black/40 border border-white/10 rounded-xl pl-9 pr-3 py-2 text-xs text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-emerald-400"
              />
            </div>
            <button
              onClick={() => setQuery((prev) => (prev === selectedSymbol ? "" : selectedSymbol))}
              className={`px-3 py-2 rounded-xl text-xs font-mono border transition cursor-pointer ${
                query === selectedSymbol
                  ? "bg-emerald-500/20 border-emerald-400 text-emerald-300"
                  : "bg-white/5 border-white/10 text-slate-300 hover:bg-white/10"
              }`}
            >
              {query === selectedSymbol ? `Clear ${selectedSymbol} filter` : `Filter for ${selectedSymbol}`}
            </button>
          </div>
        )}

        {tab === "mis" && (
          <div className="space-y-4">
            <p className="text-xs text-slate-400">
              Single 5% support hides crashes. Using item-specific minimum supports (<code className="text-emerald-300">floor = 1.5%, phi = 0.25</code>) uncovered{" "}
              <strong className="text-white">84 rare BigDrop rules</strong> verified on the 2025–2026 Test period.
            </p>
            <div className="overflow-x-auto rounded-2xl border border-white/10 bg-black/35 max-h-[360px]">
              <table className="w-full text-xs font-mono text-left">
                <thead className="sticky top-0 bg-[#0b1218] text-slate-400 border-b border-white/10">
                  <tr>
                    <th className="py-2.5 px-3">Antecedent Pattern</th>
                    <th className="py-2.5 px-3">Consequent</th>
                    <th className="py-2.5 px-3">Train Conf</th>
                    <th className="py-2.5 px-3">Train Lift</th>
                    <th className="py-2.5 px-3">Test Conf</th>
                    <th className="py-2.5 px-3">Test Lift</th>
                    <th className="py-2.5 px-3">Test Cases</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {misRules
                    .filter((r) => !q || `${r.antecedent} ${r.consequent}`.toLowerCase().includes(q))
                    .slice(0, 15)
                    .map((r, i) => (
                      <tr key={i} className="hover:bg-white/5">
                        <td className="py-2.5 px-3 text-rose-200">{r.antecedent}</td>
                        <td className="py-2.5 px-3 text-white font-semibold">{r.consequent}</td>
                        <td className="py-2.5 px-3">{(r.confidence * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-amber-300">{r.lift.toFixed(2)}x</td>
                        <td className="py-2.5 px-3 text-emerald-400 font-semibold">{(r.test_confidence * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-emerald-300">{r.test_lift.toFixed(2)}x</td>
                        <td className="py-2.5 px-3 text-slate-400">{r.test_cases}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {(tab === "predict" || tab === "comove") && (
          <div className="space-y-4">
            <p className="text-xs text-slate-400">
              {tab === "predict"
                ? "Yesterday's items (Y_*) predicting tomorrow's KSE-100 outcome (T_KSE100_*), filtered by lift >= 1.2."
                : "Same-day co-movement rules (lift >= 1.2) showing which sectors & blue-chips move in lockstep."}
            </p>
            <div className="overflow-x-auto rounded-2xl border border-white/10 bg-black/35 max-h-[360px]">
              <table className="w-full text-xs font-mono text-left">
                <thead className="sticky top-0 bg-[#0b1218] text-slate-400 border-b border-white/10">
                  <tr>
                    <th className="py-2.5 px-3">If (Antecedents)</th>
                    <th className="py-2.5 px-3">Then (Consequent)</th>
                    <th className="py-2.5 px-3">Train Conf</th>
                    <th className="py-2.5 px-3">Train Lift</th>
                    <th className="py-2.5 px-3">Test Conf</th>
                    <th className="py-2.5 px-3">Test Lift</th>
                    <th className="py-2.5 px-3">Test Cases</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {(tab === "predict" ? predictive : comovement)
                    .filter((r) => !q || `${r.antecedents_str} ${r.consequents_str}`.toLowerCase().includes(q))
                    .slice(0, 15)
                    .map((r, i) => (
                      <tr key={i} className="hover:bg-white/5">
                        <td className="py-2.5 px-3 text-slate-200">{r.antecedents_str}</td>
                        <td className="py-2.5 px-3 text-emerald-300 font-semibold">{r.consequents_str}</td>
                        <td className="py-2.5 px-3">{(r.confidence * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-sky-300">{r.lift.toFixed(2)}x</td>
                        <td className="py-2.5 px-3 text-emerald-400 font-semibold">{(r.test_confidence * 100).toFixed(1)}%</td>
                        <td className="py-2.5 px-3 text-emerald-300">{r.test_lift.toFixed(2)}x</td>
                        <td className="py-2.5 px-3 text-slate-400">{r.test_cases}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "seq" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7">
              <h4 className="text-sm font-semibold text-white mb-3">
                KSE-100 Next-Day Transition Matrix P(Next | Today)
              </h4>
              <div className="overflow-x-auto rounded-2xl border border-white/10 bg-black/35 p-3">
                <table className="w-full text-xs font-mono text-center">
                  <thead>
                    <tr className="text-slate-400">
                      <th className="py-2 px-2 text-left">Today ↓ / Next →</th>
                      {transition.labels.map((lbl) => (
                        <th key={lbl} className="py-2 px-2">
                          {lbl}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {transition.labels.map((rowLbl, rIdx) => (
                      <tr key={rowLbl}>
                        <td className="py-2 px-2 text-left font-semibold text-slate-200">{rowLbl}</td>
                        {transition.matrix[rIdx].map((val, cIdx) => {
                          const alpha = Math.min(0.85, Math.max(0.06, val * 1.6));
                          return (
                            <td
                              key={cIdx}
                              className="py-2 px-2 rounded border border-[#05080c] text-white"
                              style={{ backgroundColor: `rgba(34, 197, 94, ${alpha})` }}
                            >
                              {(val * 100).toFixed(1)}%
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="lg:col-span-5 space-y-4">
              <div className="bg-black/35 border border-white/10 rounded-2xl p-4">
                <h4 className="text-sm font-semibold text-white mb-2">
                  3-Day Falling Streak Funnel (What happens on Day 4?)
                </h4>
                <div className="space-y-2 text-xs font-mono">
                  {funnel.map((f) => (
                    <div key={f.split} className="bg-white/5 rounded-xl p-2.5 flex items-center justify-between">
                      <span className="text-slate-300">{f.split} ({f["3_fall_cases"]})</span>
                      <span className="text-emerald-400">Rise {f.day4_rise_pct}%</span>
                      <span className="text-rose-400">Fall {f.day4_fall_pct}%</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-black/35 border border-white/10 rounded-2xl p-4">
                <h4 className="text-sm font-semibold text-white mb-2">
                  Top Contiguous 3-Grams Ending in BigDrop
                </h4>
                <div className="space-y-1.5 text-xs font-mono">
                  {threeGrams.slice(0, 5).map((g, i) => (
                    <div key={i} className="flex items-center justify-between text-slate-300">
                      <span>{g.sequence}</span>
                      <span className="text-rose-300">{g.count}x</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </motion.div>
    </section>
  );
}
