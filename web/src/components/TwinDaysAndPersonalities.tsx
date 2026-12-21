import { useState } from "react";
import {
  delta,
  tone,
  pct,
  mining,
  summary,
  stocks,
  Selection,
  twins,
  dateLabel,
} from "@/lib/market";
import { Reveal, Tabs, Expandable } from "./Controls";
import { TwinDays3D, PersonalityCube3D } from "./Visuals";
function TwinDays({ card }: Pick<Selection, "card">) {
  const [active, choose] = useState(0);
  const rows = twins(card.symbol),
    day = rows[active];
  return (
    <div className="blockSection">
      <div className="heading">
        <h2>
          Historical twin days <span className="tag">{card.symbol}</span>
        </h2>
        <span className="micro">M7 / K-nearest neighbors</span>
      </div>
      <p className="note">{card.twin_days_summary}.</p>
      <div className="duo">
        <Expandable>
          <div className="subhead">
            <b>{dateLabel(day.date)}</b>
            <span>{day.regime}</span>
            <span>Distance {day.distance.toFixed(3)}</span>
            <span className={tone(day.next_ret)}>
              Next {delta(day.next_ret * 100)}
            </span>
          </div>
          <TwinDays3D card={card} active={active} choose={choose} />
        </Expandable>
        <div className="listing">
          <div className="micro">
            <span>Date</span>
            <span>Distance</span>
            <span>Next day</span>
          </div>
          {rows.map((d, i) => (
            <button
              key={d.date}
              aria-pressed={i === active}
              onMouseEnter={() => choose(i)}
              onFocus={() => choose(i)}
              onClick={() => choose(i)}
            >
              <span>{d.date}</span>
              <span>{d.distance.toFixed(3)}</span>
              <span className={tone(d.next_ret)}>
                {delta(d.next_ret * 100)}
              </span>
            </button>
          ))}
        </div>
      </div>
      <details>
        <summary>How to read the trajectories and compare k values</summary>
        <p className="note">
          Each ray ends at the return one session after a historical match.
          Brighter rays indicate closer matches. Depth orders the matches by
          distance. The selected day returned {delta(day.ret * 100)} with
          five-day volatility of {pct(day.vol5, 2)}.
        </p>
        {mining.m7_knn_k.map((r) => (
          <div key={r.k} className="dataLine">
            <span>k = {r.k}</span>Test accuracy {pct(r.test_accuracy)} · F1{" "}
            {r.test_macro_f1} · Cost {r.test_cost}
          </div>
        ))}
      </details>
    </div>
  );
}
export default function TwinDaysAndPersonalities({ card, select }: Selection) {
  const [filter, change] = useState("All");
  const group = stocks.filter(
    (p) => filter === "All" || p.personality === filter,
  );
  function jump(s: string) {
    select(s);
    document.getElementById("report-card")?.scrollIntoView({ block: "start" });
  }
  return (
    <>
      <Reveal id="twins">
        <TwinDays card={card} key={card.symbol} />
      </Reveal>
      <Reveal id="personalities">
        <div className="blockSection">
          <div className="heading">
            <h2>Stock personalities</h2>
            <Tabs
              items={["All", "Steady", "Balanced", "Aggressive", "Wild"]}
              current={filter}
              change={change}
            />
          </div>
          <p className="note">
            M8 · K-means groups {stocks.length} stocks by behavior. Select a
            stock to open its report card.
          </p>
          <div className="duo">
            <div className="cube">
              <div className="subhead">
                X · Beta　 Y · Return　 Z · Volatility
              </div>
              <PersonalityCube3D card={card} select={jump} filter={filter} />
            </div>
            <div className="listing">
              <div className="micro">
                <span>Stock</span>
                <span>Cluster</span>
                <span>Ann. return</span>
              </div>
              {group.map((s) => (
                <button
                  key={s.symbol}
                  aria-pressed={s.symbol === card.symbol}
                  onClick={() => jump(s.symbol)}
                >
                  <span>{s.symbol}</span>
                  <span>{s.personality}</span>
                  <span className={tone(s.avg_ret_ann)}>
                    {pct(s.avg_ret_ann)}
                  </span>
                </button>
              ))}
            </div>
          </div>
          <details>
            <summary>Cluster diagnostics and risk metrics</summary>
            <p className="note">
              Silhouette score by cluster count ·{" "}
              {summary.personality_k_selection
                .map((d) => d.k + " → " + d.silhouette.toFixed(3))
                .join("　")}
            </p>
            {group.map((s) => (
              <div className="dataLine" key={s.symbol}>
                <span>{s.symbol}</span>β {s.beta_kse100.toFixed(2)} · Vol{" "}
                {pct(s.volatility_ann)} · Drawdown {pct(s.max_drawdown)}
              </div>
            ))}
          </details>
        </div>
      </Reveal>
    </>
  );
}
