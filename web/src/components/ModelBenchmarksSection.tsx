import { ModelPlot } from "./AnalyticsVisuals";
import { useState } from "react";
import { mining, summary, stocks, pct, price, Selection } from "@/lib/market";
import { UI_TEXT, type Lang } from "@/lib/i18n";
import type {
  CalibrationRow,
  LiveTrackRow,
  ModelComparisonRow,
  StockCorrMatrix,
  WalkForwardRow,
} from "@/lib/types";
import { Reveal, Tabs } from "./Controls";

function DiversificationChecker({ title }: { title: string }) {
  const corrData = (mining as unknown as { stock_corr_252d?: StockCorrMatrix })
    .stock_corr_252d;
  const [picked, setPicked] = useState<string[]>(["OGDC", "HBL", "NESTLE"]);
  if (!corrData?.symbols?.length) return null;

  const toggle = (sym: string) => {
    setPicked((prev) =>
      prev.includes(sym)
        ? prev.filter((s) => s !== sym)
        : prev.length < 4
          ? [...prev, sym]
          : prev,
    );
  };

  let avgCorr: number | null = null;
  let spreadLabel = "Pick at least 2 stocks to check spread.";
  let groupSwing: number | null = null;

  if (picked.length >= 2) {
    const idxs = picked.map((s) => corrData.symbols.indexOf(s)).filter((i) => i >= 0);
    let sum = 0;
    let cnt = 0;
    for (let i = 0; i < idxs.length; i++) {
      for (let j = i + 1; j < idxs.length; j++) {
        sum += corrData.matrix[idxs[i]][idxs[j]];
        cnt++;
      }
    }
    avgCorr = cnt > 0 ? sum / cnt : 0;
    spreadLabel =
      avgCorr >= 0.5
        ? "These move together a lot"
        : avgCorr >= 0.3
          ? "Some spread"
          : "Good spread";

    const vols = picked.map(
      (s) => stocks.find((p) => p.symbol === s)?.volatility_ann ?? 0.25,
    );
    const n = picked.length;
    let varSum = 0;
    for (let i = 0; i < idxs.length; i++) {
      for (let j = 0; j < idxs.length; j++) {
        const rho = i === j ? 1 : corrData.matrix[idxs[i]][idxs[j]];
        varSum += (vols[i] * vols[j] * rho) / (n * n);
      }
    }
    groupSwing = Math.sqrt(Math.max(0, varSum));
  }

  return (
    <div className="mt-6 pt-5 border-t border-[#d3c6ae26]">
      <h3>{title}</h3>
      <p className="note">
        Select 2–4 stocks to measure how closely they moved together over the
        last 252 trading days. Cut-offs (&ge;0.50, 0.30–0.50, &lt;0.30) are
        starting rules of thumb.
      </p>
      <div className="flex flex-wrap gap-1.5 my-3">
        {corrData.symbols.map((sym) => {
          const active = picked.includes(sym);
          return (
            <button
              key={sym}
              type="button"
              aria-pressed={active}
              onClick={() => toggle(sym)}
              className="px-2 py-1 text-xs rounded border border-[#d3c6ae26] bg-[#141519] text-[#dbdde1] aria-pressed:bg-[#2b2d32] aria-pressed:border-[#e4d8bd66]"
            >
              {sym}
            </button>
          );
        })}
      </div>
      <div className="dataLine">
        <span>{spreadLabel}</span>
        {avgCorr !== null ? (
          <span>
            Avg corr {avgCorr.toFixed(2)} · Group swing{" "}
            {groupSwing !== null ? pct(groupSwing, 1) : "—"} / yr
          </span>
        ) : (
          <span>—</span>
        )}
      </div>
    </div>
  );
}

export default function ModelBenchmarksSection({
  card,
  lang = "EN",
}: Pick<Selection, "card"> & { lang?: Lang }) {
  const t = UI_TEXT[lang];
  const [tab, change] = useState("Direction");
  const isCrash = tab === "5-day crash";
  const targetKey = isCrash ? "big_drop_5d" : "up_next";
  const forecasts =
    mining.m6_stock_forecasts[
      card.symbol as keyof typeof mining.m6_stock_forecasts
    ];
  const comparison = (mining.m5_comparison as ModelComparisonRow[]).filter(
    (r) => r.target === targetKey,
  );
  const walkForward = (
    (mining as unknown as { m5_walk_forward?: WalkForwardRow[] })
      .m5_walk_forward ?? []
  ).filter((r) => r.target === targetKey);
  const calibration = (
    (mining as unknown as { m5_calibration?: CalibrationRow[] })
      .m5_calibration ?? []
  ).filter((r) => r.target === targetKey);
  const liveTrack = (
    (mining as unknown as { live_track_record?: LiveTrackRow[] })
      .live_track_record ?? []
  )[0];

  const rows = forecasts
    ? ([
        ["Yesterday", forecasts.test_mae_yesterday],
        ["SMA (5)", forecasts.test_mae_sma5],
        ["EMA (0.5)", forecasts.test_mae_ema05],
      ] as const)
    : mining.m6_forecast.map((r) => [r.method, r.test_mae] as const);
  return (
    <Reveal id="benchmarks">
      <div className="blockSection">
        <div className="heading">
          <h2>{t.modelBenchmarks}</h2>
          <Tabs
            items={["Direction", "5-day crash"]}
            current={tab}
            change={change}
          />
        </div>
        <p className="note">
          {isCrash
            ? "M5 · KSE100 · Chronological TimeSeriesSplit. Cost = FP + 3 × FN (each missed crash costs 3× a false alarm)."
            : "M5 · KSE100 · Chronological TimeSeriesSplit. Evaluated on accuracy (with 95% Wilson range), majority baseline, and total errors (FP + FN)."}
        </p>
        <ModelPlot rows={comparison} key={tab} />
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Model",
                  "CV F1",
                  "Val F1",
                  "Test F1",
                  "Accuracy (95% CI)",
                  "Baseline",
                  "Precision",
                  "Recall",
                  "FP",
                  "FN",
                  isCrash ? "Crash Cost ↓" : "Errors ↓",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {comparison.map((r) => (
                <tr key={r.model}>
                  <td>{r.model}</td>
                  {[r.cv_train_macro_f1, r.val_macro_f1, r.test_macro_f1].map(
                    (v, i) => (
                      <td key={i}>{v.toFixed(3)}</td>
                    ),
                  )}
                  <td>
                    {pct(r.test_acc)}
                    {r.test_ci_low !== undefined && r.test_ci_high !== undefined
                      ? ` (${pct(r.test_ci_low, 0)}–${pct(r.test_ci_high, 0)})`
                      : ""}
                  </td>
                  <td>
                    {r.test_baseline !== undefined
                      ? `${pct(r.test_baseline)} (${r.test_n_days ?? "—"}d)`
                      : "—"}
                  </td>
                  {[r.test_prec_1, r.test_recall_1].map((v, i) => (
                    <td key={i}>{pct(v)}</td>
                  ))}
                  <td>{r.test_fp}</td>
                  <td>{r.test_fn}</td>
                  <td
                    className={
                      r.test_cost ===
                      Math.min(...comparison.map((v) => v.test_cost))
                        ? "pos"
                        : ""
                    }
                  >
                    {r.test_cost}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="split">
          <div>
            <h3>{t.walkForwardTitle}</h3>
            <p className="note">
              Trained on all prior years and tested on each next year.
            </p>
            {walkForward.map((w) => (
              <div className="dataLine" key={w.test_year}>
                <span>
                  {w.test_year} ({w.n_days}d)
                </span>
                {pct(w.accuracy)} vs {pct(w.baseline)} base · CI{" "}
                {pct(w.ci_low, 0)}–{pct(w.ci_high, 0)}
              </div>
            ))}
          </div>
          <div>
            <h3>{t.calibrationTitle}</h3>
            <p className="note">
              Predicted chance vs what actually happened
              {calibration[0]
                ? ` · Brier ${calibration[0].brier_score.toFixed(3)}`
                : ""}
              .
            </p>
            {calibration.map((c) => (
              <div className="dataLine" key={c.prob_bin}>
                <span>
                  {c.prob_bin} ({c.n_days}d)
                </span>
                pred {pct(c.mean_pred_prob)} · actual {pct(c.observed_rate)}
              </div>
            ))}
          </div>
        </div>
        <div className="split">
          <div>
            <h3>Forecast error · {card.symbol}</h3>
            <p className="note">
              M6 · Test mean absolute error in{" "}
              {forecasts ? "rupees" : "index points"}. Shorter bars indicate
              smaller errors.
            </p>
            {rows.map(([name, v]) => (
              <div className="dataLine" key={name}>
                <span>{name}</span>
                <i
                  style={{
                    width: (35 * v) / Math.max(...rows.map((r) => r[1])) + "%",
                  }}
                />
                {price(v)}
              </div>
            ))}
          </div>
          <div>
            <h3>Anomaly detection · KSE100</h3>
            <p className="note">
              M6 · Precision measures how often flagged sessions were near an
              event.
            </p>
            {mining.m6_anomaly_eval.map((r, i) => (
              <div className="detector" key={r.detector}>
                <div className="dataLine">
                  <span>{["IQR 1.5×", "IQR 5×", "Isolation forest"][i]}</span>
                  {r.tp_near_event} of {r.total_flagged} ·{" "}
                  {pct(r.precision_vs_event)}
                </div>
                <div className="meter">
                  <i style={{ width: pct(r.precision_vs_event) }} />
                </div>
                <small>
                  {r.fp} false alarms · {r.fn} missed
                </small>
              </div>
            ))}
          </div>
        </div>
        <DiversificationChecker title={t.diversificationTitle} />
        <div className="mt-6 pt-5 border-t border-[#d3c6ae26]">
          <h3>{t.liveTrackRecordTitle}</h3>
          <div className="dataLine">
            <span>Append-only daily forecast log</span>
            {liveTrack && liveTrack.scored_with_signal > 0 && liveTrack.accuracy !== null ? (
              <span>
                {pct(liveTrack.accuracy)} ({liveTrack.scored_with_signal} scored)
              </span>
            ) : (
              <span>
                {liveTrack?.total_logged ?? 21} forecasts logged · awaiting next
                close to score
              </span>
            )}
          </div>
        </div>
        <h3 className="mt-5">Signal trust · KSE100</h3>
        {summary.trust_scores.map((s) => (
          <div key={s.signal} className="dataLine">
            <span>
              {s.signal} · {s.tier}
            </span>
            {pct(s.hit_rate, 2)} vs {pct(s.baseline_rate, 2)} · {s.n_cases}{" "}
            cases
          </div>
        ))}
      </div>
    </Reveal>
  );
}
