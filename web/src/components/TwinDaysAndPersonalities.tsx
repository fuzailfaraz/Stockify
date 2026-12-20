"use client";

import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { CheckCircle2, Compass, GitCompare, ShieldAlert, Users } from "lucide-react";
import type { StockPersonality, TwinDay } from "@/lib/types";

interface KnnKRow {
  k: number;
  val_accuracy: number;
  val_macro_f1: number;
  test_accuracy: number;
  test_macro_f1: number;
  test_cost: number;
}

interface Props {
  selectedSymbol: string;
  twinDaysBySymbol: Record<string, TwinDay[]>;
  fallbackTwinDays: TwinDay[];
  knnKSelection: KnnKRow[];
  personalities: StockPersonality[];
  onSelectSymbol: (sym: string) => void;
}

const PERS_COLORS: Record<string, string> = {
  Steady: "#22c55e",
  Balanced: "#38bdf8",
  Aggressive: "#f59e0b",
  Wild: "#ef4444",
};

export default function TwinDaysAndPersonalities({
  selectedSymbol,
  twinDaysBySymbol,
  fallbackTwinDays,
  knnKSelection,
  personalities,
  onSelectSymbol,
}: Props) {
  const twinDays = twinDaysBySymbol[selectedSymbol] ?? fallbackTwinDays;
  // Interactive Diversification Checker (PRD Persona: Bilal holds 3 bank stocks)
  const [basket, setBasket] = useState<string[]>(["HBL", "UBL", "MCB"]);

  const toggleStock = (sym: string) => {
    setBasket((prev) =>
      prev.includes(sym) ? (prev.length > 1 ? prev.filter((s) => s !== sym) : prev) : [...prev, sym]
    );
  };

  const diversificationAnalysis = useMemo(() => {
    const picked = personalities.filter((p) => basket.includes(p.symbol));
    const uniqueSectors = new Set(picked.map((p) => p.sector));
    const uniquePers = new Set(picked.map((p) => p.personality));
    const avgBeta = picked.reduce((acc, p) => acc + p.beta_kse100, 0) / Math.max(picked.length, 1);
    const avgVol = picked.reduce((acc, p) => acc + p.volatility_ann * 100, 0) / Math.max(picked.length, 1);
    const wildOrAggr = picked.filter((p) => p.personality === "Wild" || p.personality === "Aggressive").length;

    let verdict: "False Diversification" | "Moderate Mix" | "Well Diversified" = "Moderate Mix";
    let tone = "amber";
    if (uniqueSectors.size === 1 && picked.length >= 2) {
      verdict = "False Diversification";
      tone = "rose";
    } else if (uniqueSectors.size >= 3 && uniquePers.size >= 2) {
      verdict = "Well Diversified";
      tone = "emerald";
    }

    return {
      picked,
      uniqueSectors: Array.from(uniqueSectors),
      uniquePers: Array.from(uniquePers),
      avgBeta,
      avgVol,
      wildOrAggr,
      verdict,
      tone,
    };
  }, [basket, personalities]);

  const twinChartData = useMemo(
    () =>
      twinDays.map((t, i) => ({
        label: `#${i + 1} ${t.date}`,
        date: t.date,
        next_ret_pct: Number((t.next_ret * 100).toFixed(2)),
        regime: t.regime,
        distance: Number(t.distance.toFixed(3)),
      })),
    [twinDays]
  );

  const scatterByPers = useMemo(() => {
    return (["Steady", "Balanced", "Aggressive", "Wild"] as const).map((p) => ({
      name: p,
      color: PERS_COLORS[p],
      data: personalities
        .filter((s) => s.personality === p)
        .map((s) => ({
          symbol: s.symbol,
          sector: s.sector,
          vol: Number((s.volatility_ann * 100).toFixed(2)),
          beta: Number(s.beta_kse100.toFixed(2)),
          ret: Number((s.avg_ret_ann * 100).toFixed(1)),
          mdd: Number((s.max_drawdown * 100).toFixed(1)),
        })),
    }));
  }, [personalities]);

  const upCount = twinDays.filter((t) => t.up_next === 1).length;

  return (
    <>
      {/* M7: KNN Historical Twin Days */}
      <section id="twins" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.45 }}
          className="glass-panel rounded-3xl p-6 sm:p-8"
        >
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
            <div>
              <span className="text-[11px] font-mono uppercase tracking-widest text-sky-400">
                Module M7 · KNN Nearest Past Days (k = 20)
              </span>
              <h2 className="text-2xl font-bold text-white flex items-center gap-2 mt-1">
                <GitCompare className="w-6 h-6 text-sky-400" />
                {selectedSymbol} Historical Twin Days Explorer
              </h2>
              <p className="text-sm text-slate-400 mt-1">
                The 20 strictly-past <strong className="text-white">{selectedSymbol}</strong> sessions most similar to today across returns, 5d volatility, volume, and mood regime:{" "}
                <strong className="text-emerald-400">{upCount} rose</strong> vs{" "}
                <strong className="text-rose-400">{twinDays.length - upCount} fell</strong> the very next day.
              </p>
            </div>

            <div className="flex flex-wrap gap-2">
              {knnKSelection.map((row) => (
                <div
                  key={row.k}
                  className={`px-3 py-2 rounded-xl border text-xs font-mono ${
                    row.k === 5
                      ? "bg-sky-500/15 border-sky-400/50 text-sky-200"
                      : "bg-white/5 border-white/10 text-slate-300"
                  }`}
                >
                  <div className="font-bold">k = {row.k}</div>
                  <div className="text-[10px] text-slate-400">
                    Val F1: {row.val_macro_f1.toFixed(3)} · Test: {row.test_macro_f1.toFixed(3)}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-6 h-[320px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={twinChartData} margin={{ top: 10, right: 10, left: -10, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="date" tick={{ fill: "#94a3b8", fontSize: 10 }} angle={-35} textAnchor="end" height={55} />
                  <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} unit="%" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0b1218",
                      borderColor: "rgba(255,255,255,0.12)",
                      borderRadius: "12px",
                      fontSize: "12px",
                    }}
                    formatter={(val: number) => [`${val > 0 ? "+" : ""}${val}%`, "Next-Day Return"]}
                  />
                  <Bar dataKey="next_ret_pct" radius={[4, 4, 0, 0]}>
                    {twinChartData.map((entry, idx) => (
                      <Cell key={idx} fill={entry.next_ret_pct >= 0 ? "#22c55e" : "#ef4444"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="lg:col-span-6 max-h-[320px] overflow-y-auto rounded-2xl border border-white/10 bg-black/35">
              <table className="w-full text-xs font-mono text-left">
                <thead className="sticky top-0 bg-[#0b1218] text-slate-400 border-b border-white/10">
                  <tr>
                    <th className="py-2.5 px-3">Past Date</th>
                    <th className="py-2.5 px-3">Mood</th>
                    <th className="py-2.5 px-3">Day Ret</th>
                    <th className="py-2.5 px-3">Next-Day</th>
                    <th className="py-2.5 px-3">Dist</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {twinDays.map((t) => (
                    <tr key={t.date} className="hover:bg-white/5 transition">
                      <td className="py-2 px-3 text-slate-200">{t.date}</td>
                      <td className="py-2 px-3 text-slate-400">{t.regime}</td>
                      <td className="py-2 px-3 text-slate-300">
                        {t.ret >= 0 ? "+" : ""}
                        {(t.ret * 100).toFixed(2)}%
                      </td>
                      <td className={`py-2 px-3 font-semibold ${t.next_ret >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                        {t.next_ret >= 0 ? "+" : ""}
                        {(t.next_ret * 100).toFixed(2)}%
                      </td>
                      <td className="py-2 px-3 text-slate-500">{t.distance.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </motion.div>
      </section>

      {/* M8: K-Means Stock Personalities & Diversification Checker */}
      <section id="personalities" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.45 }}
          className="grid grid-cols-1 lg:grid-cols-12 gap-6"
        >
          {/* Cluster Scatter */}
          <div className="lg:col-span-7 glass-panel rounded-3xl p-6">
            <span className="text-[11px] font-mono uppercase tracking-widest text-emerald-400">
              Module M8 · K-Means Clustering (k = 4)
            </span>
            <h2 className="text-2xl font-bold text-white flex items-center gap-2 mt-1">
              <Compass className="w-6 h-6 text-emerald-400" />
              PSX Stock Personalities Map
            </h2>
            <p className="text-xs text-slate-400 mt-1 mb-4">
              Every stock clustered by annualized volatility, beta vs. KSE-100, drawdown, volume, and BigDrop frequency (Train fit). Click any stock pill below to inspect its Report Card.
            </p>

            <div className="h-[290px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis type="number" dataKey="beta" name="Beta vs KSE-100" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <YAxis type="number" dataKey="vol" name="Volatility (% ann.)" unit="%" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <ZAxis type="number" range={[90, 90]} />
                  <Tooltip
                    cursor={{ strokeDasharray: "3 3" }}
                    contentStyle={{
                      backgroundColor: "#0b1218",
                      borderColor: "rgba(255,255,255,0.12)",
                      borderRadius: "12px",
                      fontSize: "12px",
                    }}
                    formatter={(_v: unknown, _n: unknown, item: { payload?: { symbol: string; sector: string; beta: number; vol: number; mdd: number } }) => {
                      const p = item?.payload;
                      if (!p) return ["", ""];
                      return [`Vol ${p.vol}% · Beta ${p.beta} · MaxDD ${p.mdd}%`, `${p.symbol} (${p.sector})`];
                    }}
                  />
                  {scatterByPers.map((group) => (
                    <Scatter key={group.name} name={group.name} data={group.data} fill={group.color} />
                  ))}
                </ScatterChart>
              </ResponsiveContainer>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mt-4">
              {scatterByPers.map((group) => (
                <div key={group.name} className="bg-black/35 border border-white/10 rounded-2xl p-3">
                  <div className="flex items-center gap-2 text-xs font-semibold text-white mb-2">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: group.color }} />
                    {group.name}
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {group.data.map((d) => (
                      <button
                        key={d.symbol}
                        onClick={() => onSelectSymbol(d.symbol)}
                        className="px-2 py-0.5 rounded bg-white/5 hover:bg-emerald-500/20 hover:text-emerald-300 text-[11px] font-mono text-slate-300 transition cursor-pointer"
                      >
                        {d.symbol}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Interactive Portfolio Diversification Checker */}
          <div className="lg:col-span-5 glass-panel rounded-3xl p-6 flex flex-col justify-between">
            <div>
              <span className="text-[11px] font-mono uppercase tracking-widest text-amber-400">
                Interactive Risk Tool · Bilal Persona Check
              </span>
              <h3 className="text-xl font-bold text-white flex items-center gap-2 mt-1">
                <Users className="w-5 h-5 text-amber-400" />
                Am I Actually Diversified?
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Tap stocks in your hypothetical portfolio. Holding 3 banks looks diversified by name, yet M2 rules &amp; K-Means reveal hidden concentration.
              </p>

              <div className="flex flex-wrap gap-1.5 mt-4">
                {personalities.map((p) => {
                  const active = basket.includes(p.symbol);
                  return (
                    <button
                      key={p.symbol}
                      onClick={() => toggleStock(p.symbol)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-mono border transition cursor-pointer ${
                        active
                          ? "bg-emerald-500/20 border-emerald-400/60 text-emerald-200 font-semibold"
                          : "bg-white/5 border-white/10 text-slate-400 hover:bg-white/10"
                      }`}
                    >
                      {p.symbol}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="mt-5 rounded-2xl bg-black/45 border border-white/10 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-slate-400">Diversification Verdict</span>
                <span
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold ${
                    diversificationAnalysis.tone === "emerald"
                      ? "bg-emerald-500/20 text-emerald-300"
                      : diversificationAnalysis.tone === "rose"
                      ? "bg-rose-500/20 text-rose-300"
                      : "bg-amber-500/20 text-amber-300"
                  }`}
                >
                  {diversificationAnalysis.tone === "emerald" ? (
                    <CheckCircle2 className="w-3.5 h-3.5" />
                  ) : (
                    <ShieldAlert className="w-3.5 h-3.5" />
                  )}
                  {diversificationAnalysis.verdict}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 text-center font-mono">
                <div className="bg-white/5 rounded-xl p-2.5">
                  <div className="text-lg font-bold text-white">{diversificationAnalysis.uniqueSectors.length}</div>
                  <div className="text-[10px] text-slate-400">Sectors</div>
                </div>
                <div className="bg-white/5 rounded-xl p-2.5">
                  <div className="text-lg font-bold text-white">{diversificationAnalysis.avgVol.toFixed(1)}%</div>
                  <div className="text-[10px] text-slate-400">Avg Ann. Vol</div>
                </div>
                <div className="bg-white/5 rounded-xl p-2.5">
                  <div className="text-lg font-bold text-white">{diversificationAnalysis.avgBeta.toFixed(2)}</div>
                  <div className="text-[10px] text-slate-400">Avg Beta</div>
                </div>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed">
                Sectors held: <strong className="text-white">{diversificationAnalysis.uniqueSectors.join(", ")}</strong>.{" "}
                {diversificationAnalysis.verdict === "False Diversification"
                  ? "Warning: All selected stocks sit in the same sector and tend to fall together on stress days."
                  : diversificationAnalysis.verdict === "Well Diversified"
                  ? "Good spread across multiple sectors and stock personalities."
                  : "Try mixing at least 3 distinct sectors (e.g., Bank + Fertilizer + Defensive/Tech) to lower co-movement risk."}
              </p>

              <div className="flex gap-2">
                <button
                  onClick={() => setBasket(["HBL", "UBL", "MCB"])}
                  className="text-[11px] font-mono px-2.5 py-1 rounded bg-white/5 hover:bg-white/10 text-slate-300 cursor-pointer"
                >
                  Preset: 3 Banks (Bilal)
                </button>
                <button
                  onClick={() => setBasket(["FFC", "MCB", "NESTLE", "OGDC"])}
                  className="text-[11px] font-mono px-2.5 py-1 rounded bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 cursor-pointer"
                >
                  Preset: Balanced Mix
                </button>
              </div>
            </div>
          </div>
        </motion.div>
      </section>
    </>
  );
}
