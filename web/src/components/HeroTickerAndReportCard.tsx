"use client";

import { motion, AnimatePresence } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Flame,
  Languages,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import type { ReportCard, TrustScore } from "@/lib/types";

interface Props {
  cards: ReportCard[];
  selectedSymbol: string;
  onSelectSymbol: (sym: string) => void;
  romanUrdu: boolean;
  onToggleRomanUrdu: () => void;
  trustScores: TrustScore[];
  latestDate: string;
  stockForecasts?: Record<string, { test_mae_yesterday: number; test_mae_sma5: number; test_mae_ema05: number }>;
}

const COLOR_STYLES = {
  GREEN: {
    ring: "border-emerald-500/40",
    glow: "shadow-[0_0_80px_-15px_rgba(34,197,94,0.45)]",
    badge: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
    dot: "bg-emerald-400",
    accent: "text-emerald-400",
    bar: "bg-emerald-500",
    labelEn: "LOW RISK / POSITIVE",
  },
  YELLOW: {
    ring: "border-amber-500/40",
    glow: "shadow-[0_0_80px_-15px_rgba(245,158,11,0.40)]",
    badge: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    dot: "bg-amber-400",
    accent: "text-amber-400",
    bar: "bg-amber-500",
    labelEn: "CAUTION / MIXED SIGNALS",
  },
  RED: {
    ring: "border-rose-500/45",
    glow: "shadow-[0_0_80px_-15px_rgba(239,68,68,0.45)]",
    badge: "bg-rose-500/15 text-rose-300 border-rose-500/45",
    dot: "bg-rose-400",
    accent: "text-rose-400",
    bar: "bg-rose-500",
    labelEn: "HIGH RISK / PAUSE",
  },
};

export default function HeroTickerAndReportCard({
  cards,
  selectedSymbol,
  onSelectSymbol,
  romanUrdu,
  onToggleRomanUrdu,
  trustScores,
  latestDate,
  stockForecasts,
}: Props) {
  const active = cards.find((c) => c.symbol === selectedSymbol) ?? cards[0];
  const st = COLOR_STYLES[active.color] ?? COLOR_STYLES.YELLOW;
  const stkFc = stockForecasts?.[active.symbol];
  const dirProbPct = Math.round(
    (active.direction_prob_up >= 0.5 ? active.direction_prob_up : 1 - active.direction_prob_up) * 100
  );
  const isUpCall = active.direction_prob_up >= 0.5;

  return (
    <header className="relative">
      {/* Live PSX Marquee Tape */}
      <div className="border-b border-white/10 bg-black/70 backdrop-blur-md overflow-hidden py-2">
        <div className="animate-marquee flex items-center gap-6 px-4 text-xs font-mono">
          {[...cards, ...cards].map((item, idx) => {
            const up = item.ret_pct >= 0;
            const isSel = item.symbol === selectedSymbol;
            return (
              <button
                key={`${item.symbol}-${idx}`}
                onClick={() => onSelectSymbol(item.symbol)}
                className={`flex items-center gap-2 px-2.5 py-1 rounded-md transition cursor-pointer ${
                  isSel ? "bg-emerald-500/20 border border-emerald-500/40" : "hover:bg-white/5"
                }`}
              >
                <span className="font-semibold text-white">{item.symbol}</span>
                <span className="text-slate-400">{item.close.toLocaleString()}</span>
                <span className={`flex items-center font-medium ${up ? "text-emerald-400" : "text-rose-400"}`}>
                  {up ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
                  {item.ret_pct >= 0 ? "+" : ""}
                  {item.ret_pct.toFixed(2)}%
                </span>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-slate-400">
                  {item.personality === "Market Index" ? "INDEX" : item.personality}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Top Navigation & Controls */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-4">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="flex items-center gap-4">
            <img
              src="/stockify-logo.png"
              alt="Stockify Logo"
              className="h-11 w-auto rounded-lg object-contain border border-white/10 bg-black px-2 py-1"
            />
            <div>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-widest text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 px-2.5 py-0.5 rounded-full">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  PSX Observatory · {latestDate}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Explainable PSX Risk & Direction Guide · 2018–2026 (2,221 Trading Days)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <nav className="hidden lg:flex items-center gap-1 text-xs text-slate-300 bg-white/5 border border-white/10 rounded-full px-2 py-1">
              {[
                ["#report-card", "Report Card"],
                ["#timeline", "Regimes & Events"],
                ["#twins", "KNN Twins"],
                ["#personalities", "Diversification"],
                ["#patterns", "Rules & MIS"],
                ["#benchmarks", "Trust & Models"],
              ].map(([href, label]) => (
                <a
                  key={href}
                  href={href}
                  className="px-3 py-1 rounded-full hover:bg-white/10 hover:text-emerald-300 transition"
                >
                  {label}
                </a>
              ))}
            </nav>

            <button
              onClick={onToggleRomanUrdu}
              className={`flex items-center gap-2 px-3.5 py-2 rounded-full text-xs font-medium border transition cursor-pointer ${
                romanUrdu
                  ? "bg-emerald-500/20 border-emerald-400/50 text-emerald-200"
                  : "bg-white/5 border-white/15 text-slate-300 hover:bg-white/10"
              }`}
            >
              <Languages className="w-3.5 h-3.5" />
              {romanUrdu ? "Roman Urdu: ON" : "Roman Urdu: OFF"}
            </button>
          </div>
        </div>

        {/* Hero Headline + Symbol Selector */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55 }}
          className="mt-8 flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6"
        >
          <div className="max-w-2xl">
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white leading-[1.08]">
              Understand PSX risk in{" "}
              <span className="bg-gradient-to-r from-emerald-400 via-teal-300 to-emerald-500 bg-clip-text text-transparent">
                plain language
              </span>
              , backed by 9 years of evidence.
            </h1>
            <p className="mt-3 text-sm sm:text-base text-slate-400 leading-relaxed">
              No hype, no black boxes. Every call combines Apriori co-movement rules, MIS crash patterns,
              sequence transitions, chronological ensembles, KNN Historical Twin Days, and K-Means mood regimes —
              always stamped with its honest Test-Set Trust Score.
            </p>
          </div>

          <div className="glass-panel rounded-2xl p-3 flex flex-col gap-2 min-w-[280px]">
            <label className="text-[11px] font-mono uppercase tracking-wider text-slate-400 px-1">
              Inspect Index or Stock Report Card
            </label>
            <div className="flex flex-wrap gap-1.5 max-w-md">
              {["KSE100", "PSO", "OGDC", "UBL", "NESTLE", "MEBL", "LUCK", "EFERT", "TRG"].map((sym) => {
                const c = cards.find((x) => x.symbol === sym);
                const dotCls =
                  c?.color === "GREEN"
                    ? "bg-emerald-400"
                    : c?.color === "RED"
                    ? "bg-rose-400"
                    : "bg-amber-400";
                return (
                  <button
                    key={sym}
                    onClick={() => onSelectSymbol(sym)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-mono transition cursor-pointer flex items-center gap-1.5 ${
                      selectedSymbol === sym
                        ? "bg-emerald-500 text-black font-semibold shadow-lg shadow-emerald-500/25"
                        : "bg-white/5 text-slate-300 hover:bg-white/10"
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${selectedSymbol === sym ? "bg-black" : dotCls}`} />
                    {sym}
                  </button>
                );
              })}
              <select
                value={selectedSymbol}
                onChange={(e) => onSelectSymbol(e.target.value)}
                aria-label="Select any PSX symbol"
                className="bg-[#0b1218] border border-white/15 rounded-lg px-2.5 py-1 text-xs font-mono text-emerald-300 focus:outline-none focus:border-emerald-400"
              >
                {cards.map((c) => (
                  <option key={c.symbol} value={c.symbol}>
                    {c.symbol} ({c.sector})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </motion.div>

        {/* Main Animated Report Card (M9) */}
        <section id="report-card" className="mt-7">
          <AnimatePresence mode="wait">
            <motion.div
              key={active.symbol}
              initial={{ opacity: 0, y: 12, scale: 0.99 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -8, scale: 0.99 }}
              transition={{ duration: 0.3 }}
              className={`glass-panel rounded-3xl p-6 sm:p-8 border ${st.ring} ${st.glow} relative overflow-hidden`}
            >
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
                {/* Left Traffic-Light Status */}
                <div className="lg:col-span-5 flex flex-col gap-4">
                  <div className="flex items-center justify-between">
                    <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-mono border ${st.badge}`}>
                      <span className={`w-2 h-2 rounded-full ${st.dot} animate-ping`} />
                      {active.color} · {st.labelEn}
                    </span>
                    <span className="text-xs font-mono text-slate-400">
                      {active.sector} · {active.personality}
                    </span>
                  </div>

                  <div className="flex items-baseline gap-4">
                    <h2 className="text-4xl sm:text-5xl font-bold tracking-tight text-white">
                      {active.symbol}
                    </h2>
                    <div className="font-mono">
                      <div className="text-xl text-slate-200 font-semibold">
                        PKR {active.close.toLocaleString()}
                      </div>
                      <div
                        className={`text-xs flex items-center gap-1 ${
                          active.ret_pct >= 0 ? "text-emerald-400" : "text-rose-400"
                        }`}
                      >
                        {active.ret_pct >= 0 ? "+" : ""}
                        {active.ret_pct.toFixed(2)}% last close ({active.date})
                      </div>
                    </div>
                  </div>

                  {/* Probability Bar */}
                  <div className="bg-black/40 border border-white/10 rounded-2xl p-4">
                    <div className="flex items-center justify-between text-xs mb-2">
                      <span className="text-slate-300 font-medium flex items-center gap-1.5">
                        {isUpCall ? (
                          <TrendingUp className="w-4 h-4 text-emerald-400" />
                        ) : (
                          <AlertTriangle className="w-4 h-4 text-amber-400" />
                        )}
                        Tomorrow Direction: <strong className="text-white">{active.direction_call}</strong>
                      </span>
                      <span className="font-mono text-emerald-300">
                        Trust: {active.trust_tier} ({active.trust_cases} test days)
                      </span>
                    </div>
                    <div className="w-full h-2.5 rounded-full bg-white/10 overflow-hidden">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${dirProbPct}%` }}
                        transition={{ duration: 0.7, ease: "easeOut" }}
                        className={`h-full rounded-full ${st.bar}`}
                      />
                    </div>
                  </div>

                  {romanUrdu && (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="rounded-2xl bg-emerald-500/10 border border-emerald-500/25 px-4 py-3 text-sm text-emerald-200"
                    >
                      <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400 block mb-0.5">
                        Roman Urdu Summary
                      </span>
                      “{active.roman_urdu}”
                    </motion.div>
                  )}
                </div>

                {/* Right 4 Signal Cards + Plain-Language Why */}
                <div className="lg:col-span-7 flex flex-col gap-4">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="bg-black/40 border border-white/10 rounded-2xl p-3.5">
                      <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                        <Activity className="w-3.5 h-3.5 text-emerald-400" />
                        Mood Today
                      </div>
                      <div className="text-lg font-bold text-white mt-1">{active.mood_today}</div>
                      <div className="text-[11px] text-slate-400">K-Means k=3</div>
                    </div>

                    <div className="bg-black/40 border border-white/10 rounded-2xl p-3.5">
                      <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                        <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                        Crash Watch (5d)
                      </div>
                      <div className="text-lg font-bold text-white mt-1">{active.crash_watch_5d}</div>
                      <div className="text-[11px] text-slate-400 font-mono">
                        P(BigDrop): {(active.crash_prob_5d * 100).toFixed(1)}%
                      </div>
                    </div>

                    <div className="bg-black/40 border border-white/10 rounded-2xl p-3.5">
                      <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                        <Flame className="w-3.5 h-3.5 text-sky-400" />
                        Abnormal Today
                      </div>
                      <div className="text-lg font-bold text-white mt-1">
                        {active.abnormal_today.split(",")[0]}
                      </div>
                      <div className="text-[11px] text-slate-400 font-mono">
                        {active.abnormal_today.split(",")[1]?.trim() ?? "Normal"}
                      </div>
                    </div>

                    <div className="bg-black/40 border border-white/10 rounded-2xl p-3.5">
                      <div className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                        <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                        Sector Breadth
                      </div>
                      <div className="text-sm font-semibold text-white mt-1.5 leading-snug">
                        {active.sector_breadth}
                      </div>
                    </div>
                  </div>

                  {/* Plain-language Why + Twin Days */}
                  <div className="bg-black/40 border border-white/10 rounded-2xl p-4 space-y-2.5 text-sm">
                    <div className="flex items-start gap-2.5">
                      <Sparkles className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                      <div>
                        <span className="font-semibold text-white">Why: </span>
                        <span className="text-slate-300">{active.why}</span>
                      </div>
                    </div>
                    <div className="flex items-start gap-2.5">
                      <TrendingUp className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
                      <div>
                        <span className="font-semibold text-white">Historical Twin Days (KNN): </span>
                        <span className="text-slate-300">{active.twin_days_summary}</span>
                      </div>
                    </div>
                    <div className="pt-2 border-t border-white/10 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400 font-mono">
                      <span>{active.disclaimer}</span>
                      <span>
                        {active.symbol} Tree Test Hit:{" "}
                        {active.trust_hit_rate !== undefined
                          ? `${(active.trust_hit_rate * 100).toFixed(1)}% vs ${((active.trust_baseline ?? 0.5) * 100).toFixed(1)}% base`
                          : `${trustScores[0]?.tier}`}
                        {stkFc ? ` · Yest MAE: PKR ${stkFc.test_mae_yesterday}` : ""}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          </AnimatePresence>
        </section>
      </div>
    </header>
  );
}
