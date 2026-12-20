"use client";

import { motion } from "framer-motion";
import { Award, BarChart3, CheckCircle, Cpu, Shield } from "lucide-react";
import type { ModelComparisonRow, TrustScore } from "@/lib/types";

interface ForecastRow {
  method: string;
  val_mae: number;
  test_mae: number;
  test_rmse: number;
}

interface AnomalyEvalRow {
  detector: string;
  total_flagged: number;
  tp_near_event: number;
  fp: number;
  fn: number;
  precision_vs_event: number;
}

interface Props {
  modelComparison: ModelComparisonRow[];
  forecast: ForecastRow[];
  anomalyEval: AnomalyEvalRow[];
  trustScores: TrustScore[];
}

export default function ModelBenchmarksSection({
  modelComparison,
  forecast,
  anomalyEval,
  trustScores,
}: Props) {
  const upModels = modelComparison.filter((m) => m.target === "up_next");
  const crashModels = modelComparison.filter((m) => m.target === "big_drop_5d");

  return (
    <section id="benchmarks" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 pb-16">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.12 }}
        transition={{ duration: 0.45 }}
        className="space-y-6"
      >
        {/* M5 & M6 Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 glass-panel rounded-3xl p-6">
            <span className="text-[11px] font-mono uppercase tracking-widest text-emerald-400">
              Module M5 · Chronological Evaluation (Labs 8 &amp; 11)
            </span>
            <h3 className="text-xl font-bold text-white flex items-center gap-2 mt-1">
              <Cpu className="w-5 h-5 text-emerald-400" />
              Direction &amp; 5-Day Crash Risk Benchmarks
            </h3>
            <p className="text-xs text-slate-400 mt-1 mb-4">
              Evaluated once on Test (2025–2026) with TimeSeriesSplit CV and asymmetric crash cost{" "}
              <code className="text-amber-300">Cost = FP + 3 × FN</code>.
            </p>

            <div className="space-y-4">
              <div>
                <div className="text-xs font-mono text-slate-300 mb-2">
                  Target: Next-Day Direction (<code className="text-emerald-300">up_next</code>)
                </div>
                <div className="overflow-x-auto rounded-2xl border border-white/10 bg-black/35">
                  <table className="w-full text-xs font-mono text-left">
                    <thead className="bg-[#0b1218] text-slate-400 border-b border-white/10">
                      <tr>
                        <th className="py-2 px-3">Model</th>
                        <th className="py-2 px-3">Val F1</th>
                        <th className="py-2 px-3">Test F1</th>
                        <th className="py-2 px-3">Test Acc</th>
                        <th className="py-2 px-3">Cost</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {upModels.map((m) => (
                        <tr key={m.model} className="hover:bg-white/5">
                          <td className="py-2 px-3 text-white font-medium">{m.model}</td>
                          <td className="py-2 px-3">{m.val_macro_f1.toFixed(4)}</td>
                          <td className="py-2 px-3 text-emerald-400 font-semibold">{m.test_macro_f1.toFixed(4)}</td>
                          <td className="py-2 px-3">{(m.test_acc * 100).toFixed(1)}%</td>
                          <td className="py-2 px-3 text-slate-300">{m.test_cost}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div>
                <div className="text-xs font-mono text-slate-300 mb-2">
                  Target: 5-Day Crash Risk (<code className="text-rose-300">big_drop_5d</code>)
                </div>
                <div className="overflow-x-auto rounded-2xl border border-white/10 bg-black/35">
                  <table className="w-full text-xs font-mono text-left">
                    <thead className="bg-[#0b1218] text-slate-400 border-b border-white/10">
                      <tr>
                        <th className="py-2 px-3">Model</th>
                        <th className="py-2 px-3">Val F1</th>
                        <th className="py-2 px-3">Test F1</th>
                        <th className="py-2 px-3">Recall (1)</th>
                        <th className="py-2 px-3">Cost (FP+3FN)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {crashModels.map((m) => (
                        <tr key={m.model} className="hover:bg-white/5">
                          <td className="py-2 px-3 text-white font-medium">{m.model}</td>
                          <td className="py-2 px-3">{m.val_macro_f1.toFixed(4)}</td>
                          <td className="py-2 px-3 text-emerald-400 font-semibold">{m.test_macro_f1.toFixed(4)}</td>
                          <td className="py-2 px-3">{(m.test_recall_1 * 100).toFixed(1)}%</td>
                          <td className="py-2 px-3 text-amber-300">{m.test_cost}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>

          {/* M6 Forecasting & Anomaly Precision */}
          <div className="lg:col-span-5 glass-panel rounded-3xl p-6 flex flex-col justify-between gap-4">
            <div>
              <span className="text-[11px] font-mono uppercase tracking-widest text-sky-400">
                Module M6 · Lab 12 Random-Walk Honesty &amp; Anomalies
              </span>
              <h3 className="text-xl font-bold text-white flex items-center gap-2 mt-1">
                <BarChart3 className="w-5 h-5 text-sky-400" />
                Forecasting MAE &amp; IQR Alert Precision
              </h3>
              <div className="mt-3 overflow-x-auto rounded-2xl border border-white/10 bg-black/35">
                <table className="w-full text-xs font-mono text-left">
                  <thead className="bg-[#0b1218] text-slate-400 border-b border-white/10">
                    <tr>
                      <th className="py-2 px-3">Method</th>
                      <th className="py-2 px-3">Val MAE</th>
                      <th className="py-2 px-3">Test MAE</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {forecast.slice(0, 6).map((f) => (
                      <tr key={f.method} className="hover:bg-white/5">
                        <td className="py-2 px-3 text-white">{f.method}</td>
                        <td className="py-2 px-3 text-sky-300">{f.val_mae.toFixed(1)}</td>
                        <td className="py-2 px-3 text-slate-300">{f.test_mae.toFixed(1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <div className="text-xs font-mono text-slate-300 mb-2">
                Anomaly Detectors vs Known Pakistan Events
              </div>
              <div className="grid grid-cols-3 gap-2">
                {anomalyEval.map((a) => (
                  <div key={a.detector} className="bg-black/40 border border-white/10 rounded-xl p-3 font-mono">
                    <div className="text-[10px] text-slate-400">{a.detector.replace("flag_", "")}</div>
                    <div className="text-lg font-bold text-white mt-0.5">{(a.precision_vs_event * 100).toFixed(0)}%</div>
                    <div className="text-[10px] text-emerald-400">
                      {a.tp_near_event}/{a.total_flagged} near events
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* M9 Trust Ledger & Disclaimer */}
        <div className="glass-panel rounded-3xl p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="space-y-1 max-w-xl">
            <div className="flex items-center gap-2 text-emerald-400 text-xs font-mono uppercase tracking-wider">
              <Award className="w-4 h-4" />
              Module M9 · Honest Signal Trust Ledger (Test Set)
            </div>
            <p className="text-xs text-slate-400">
              Every Stockify output reports its empirical hit rate against a naive majority/frequency baseline on unseen 2025–2026 data.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 flex-1">
            {trustScores.map((t) => (
              <div key={t.signal} className="bg-black/40 border border-white/10 rounded-2xl p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{t.signal}</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">
                    {t.tier}
                  </span>
                </div>
                <div className="text-xs font-mono text-slate-300 mt-2 flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                  Hit {(t.hit_rate * 100).toFixed(1)}% vs {(t.baseline_rate * 100).toFixed(1)}% base ({t.n_cases} cases)
                </div>
              </div>
            ))}
          </div>
        </div>

        <footer className="border-t border-white/10 pt-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-500" />
            <span>
              <strong>Stockify</strong> · Educational Data Mining Project (PSX 2018–2026). Not financial advice; does not guarantee returns.
            </span>
          </div>
          <span className="font-mono">Fuzail Faraz (241201010) · DS-01 · random_state=7</span>
        </footer>
      </motion.div>
    </section>
  );
}
