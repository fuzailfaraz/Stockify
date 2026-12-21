import { ModelPlot } from "./AnalyticsVisuals";
import { useState } from "react";
import { mining, summary, pct, price, Selection } from "@/lib/market";
import { Reveal, Tabs } from "./Controls";

export default function ModelBenchmarksSection({
  card,
}: Pick<Selection, "card">) {
  const [tab, change] = useState("Direction");
  const forecasts =
    mining.m6_stock_forecasts[
      card.symbol as keyof typeof mining.m6_stock_forecasts
    ];
  const comparison = mining.m5_comparison.filter(
    (r) => r.target === (tab === "Direction" ? "up_next" : "big_drop_5d"),
  );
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
          <h2>Model benchmarks</h2>
          <Tabs
            items={["Direction", "5-day crash"]}
            current={tab}
            change={change}
          />
        </div>
        <p className="note">
          M5 · KSE100 · Chronological TimeSeriesSplit. Cost = FP + 3 × FN. Each
          missed positive costs three times as much as a false alarm.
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
                  "Accuracy",
                  "Precision",
                  "Recall",
                  "FP",
                  "FN",
                  "Cost ↓",
                ].map((t) => (
                  <th key={t}>{t}</th>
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
                  {[r.test_acc, r.test_prec_1, r.test_recall_1].map((v, i) => (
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
        <h3>Signal trust · KSE100</h3>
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
