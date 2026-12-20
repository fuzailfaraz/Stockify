"use client";

import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  ReferenceDot,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Calendar, Layers, Zap } from "lucide-react";
import type { EventImpactRow, MarketPoint, StockPoint } from "@/lib/types";

interface Props {
  selectedSymbol: string;
  kseSeries: MarketPoint[];
  stockSeries: Record<string, StockPoint[]>;
  eventImpact: EventImpactRow[];
}

export default function MarketTimelineChart({
  selectedSymbol,
  kseSeries,
  stockSeries,
  eventImpact,
}: Props) {
  const [range, setRange] = useState<"3M" | "6M" | "1Y" | "ALL">(selectedSymbol === "KSE100" ? "1Y" : "1Y");
  const [showSma, setShowSma] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [showVol, setShowVol] = useState(false);

  const isIndex = selectedSymbol === "KSE100";

  const chartData = useMemo(() => {
    const raw: Array<MarketPoint | StockPoint> = isIndex ? kseSeries : stockSeries[selectedSymbol] ?? kseSeries;
    const counts = { "3M": 65, "6M": 130, "1Y": 260, ALL: raw.length };
    const n = isIndex ? counts[range] : Math.min(counts[range], raw.length);
    return raw.slice(-n);
  }, [isIndex, kseSeries, stockSeries, selectedSymbol, range]);

  const highlightedEvents = useMemo(() => {
    if (!isIndex || !showEvents) return [];
    return (chartData as MarketPoint[]).filter(
      (d) => d.abn50 === 1 || d.budget === 1 || d.imf === 1
    );
  }, [chartData, isIndex, showEvents]);

  return (
    <section id="timeline" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.15 }}
        transition={{ duration: 0.45 }}
        className="grid grid-cols-1 lg:grid-cols-12 gap-6"
      >
        {/* Interactive Price + SMA + Regime + Event Overlay */}
        <div className="lg:col-span-8 glass-panel rounded-3xl p-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-5">
            <div>
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                <Layers className="w-5 h-5 text-emerald-400" />
                {selectedSymbol} Price Trajectory & Market Regime Overlay
              </h3>
              <p className="text-xs text-slate-400">
                {isIndex
                  ? "Full 2018–2026 KSE-100 history with 10-day SMA, K-Means regimes, and Pakistan macro markers."
                  : `Last 260 PSX trading sessions for ${selectedSymbol} (corporate-action adjusted).`}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {(isIndex ? (["3M", "6M", "1Y", "ALL"] as const) : (["3M", "6M", "1Y"] as const)).map((r) => (
                <button
                  key={r}
                  onClick={() => setRange(r)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-mono transition cursor-pointer ${
                    range === r
                      ? "bg-emerald-500 text-black font-semibold"
                      : "bg-white/5 text-slate-300 hover:bg-white/10"
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mb-4 text-xs">
            <button
              onClick={() => setShowSma((s) => !s)}
              className={`px-2.5 py-1 rounded-full border transition cursor-pointer ${
                showSma
                  ? "bg-sky-500/15 border-sky-400/40 text-sky-300"
                  : "bg-white/5 border-white/10 text-slate-400"
              }`}
            >
              10d SMA
            </button>
            {isIndex && (
              <>
                <button
                  onClick={() => setShowVol((s) => !s)}
                  className={`px-2.5 py-1 rounded-full border transition cursor-pointer ${
                    showVol
                      ? "bg-amber-500/15 border-amber-400/40 text-amber-300"
                      : "bg-white/5 border-white/10 text-slate-400"
                  }`}
                >
                  Annualized 20d Volatility (%)
                </button>
                <button
                  onClick={() => setShowEvents((s) => !s)}
                  className={`px-2.5 py-1 rounded-full border transition cursor-pointer ${
                    showEvents
                      ? "bg-rose-500/15 border-rose-400/40 text-rose-300"
                      : "bg-white/5 border-white/10 text-slate-400"
                  }`}
                >
                  Budget / IMF / Extreme Anomaly Markers
                </button>
              </>
            )}
          </div>

          <div className="h-[320px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22c55e" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  minTickGap={36}
                />
                <YAxis
                  yAxisId="left"
                  domain={["auto", "auto"]}
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(0)}k` : String(v))}
                />
                {isIndex && showVol && (
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    tick={{ fill: "#f59e0b", fontSize: 11 }}
                    tickFormatter={(v) => `${v}%`}
                  />
                )}
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0b1218",
                    borderColor: "rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                  formatter={(value: number | string, name: string) => [
                    typeof value === "number" ? value.toLocaleString() : value,
                    name,
                  ]}
                />
                <Area
                  yAxisId="left"
                  type="monotone"
                  dataKey="close"
                  name={`${selectedSymbol} Close`}
                  stroke="#22c55e"
                  strokeWidth={2}
                  fill="url(#priceFill)"
                />
                {showSma && (
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="sma10"
                    name="10d SMA"
                    stroke="#38bdf8"
                    strokeWidth={1.5}
                    dot={false}
                  />
                )}
                {isIndex && showVol && (
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="vol20"
                    name="20d Vol (% ann.)"
                    stroke="#f59e0b"
                    strokeWidth={1.2}
                    dot={false}
                  />
                )}
                {highlightedEvents.slice(-25).map((ev) => (
                  <ReferenceDot
                    key={ev.date}
                    yAxisId="left"
                    x={ev.date}
                    y={ev.close}
                    r={4}
                    fill={ev.abn50 === 1 ? "#ef4444" : ev.imf === 1 ? "#f59e0b" : "#a855f7"}
                    stroke="#05080c"
                    strokeWidth={1.5}
                  />
                ))}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pakistan Event Layer Impact (USP #4) */}
        <div className="lg:col-span-4 glass-panel rounded-3xl p-6 flex flex-col justify-between">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Calendar className="w-5 h-5 text-amber-400" />
              Pakistan Event Layer Impact
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Why global tools fail on PSX: average daily |return| and BigDrop risk during local macro catalysts vs. normal days.
            </p>
          </div>

          <div className="h-[230px] w-full mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={eventImpact} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis type="number" tick={{ fill: "#94a3b8", fontSize: 10 }} unit="%" />
                <YAxis
                  type="category"
                  dataKey="event"
                  width={125}
                  tick={{ fill: "#e2e8f0", fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0b1218",
                    borderColor: "rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Bar dataKey="big_drop_rate_pct" name="Event BigDrop %" fill="#ef4444" radius={[0, 4, 4, 0]} />
                <Bar dataKey="baseline_big_drop_pct" name="Normal Day %" fill="#334155" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-3 rounded-2xl bg-amber-500/10 border border-amber-500/25 p-3 text-xs text-amber-200 flex items-start gap-2">
            <Zap className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <span>
              <strong>IMF &amp; Political Shocks</strong> trigger BigDrops at{" "}
              <strong className="font-mono">{eventImpact[2]?.big_drop_rate_pct}%</strong> vs{" "}
              <strong className="font-mono">{eventImpact[2]?.baseline_big_drop_pct}%</strong> on ordinary trading days.
            </span>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
