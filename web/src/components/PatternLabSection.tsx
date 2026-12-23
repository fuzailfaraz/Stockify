import { RuleFlow } from "./AnalyticsVisuals";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { mining, pct, Selection } from "@/lib/market";
import { formatRuleToken, UI_TEXT, type Lang } from "@/lib/i18n";
import { Reveal, Tabs } from "./Controls";

function Sequences() {
  const { labels, matrix } = mining.m4_transition;
  const [row, choose] = useState(0);
  const [split, setSplit] = useState("Full");
  const f = mining.m4_funnel.find((r) => r.split.startsWith(split))!;
  const best = matrix[row].indexOf(Math.max(...matrix[row]));
  return (
    <>
      <div className="split">
        <div>
          <h3>Markov transitions · KSE100</h3>
          <p className="note">Select a row to compare next-day outcomes.</p>
          <div className="matrix">
            <span>From ↓</span>
            {labels.map((s) => (
              <span key={s}>{s}</span>
            ))}
            {matrix.map((r, i) => (
              <button
                key={i}
                aria-pressed={i === row}
                onClick={() => choose(i)}
              >
                <span>{labels[i]}</span>
                {r.map((p, j) => (
                  <span
                    key={j}
                    style={{
                      backgroundColor: "rgba(215,218,228," + p * 0.95 + ")",
                    }}
                  >
                    {pct(p)}
                  </span>
                ))}
              </button>
            ))}
          </div>
          <p className="note">
            After {labels[row]}, the most common outcome was {labels[best]} (
            {pct(matrix[row][best], 2)}).
          </p>
        </div>
        <div>
          <h3>Three consecutive declines</h3>
          <p className="note">Day four outcomes · {f.split}</p>
          <Tabs
            items={["Train", "Test", "Full"]}
            current={split}
            change={setSplit}
          />
          <div className="flow">
            Drop <ArrowRight /> Drop <ArrowRight /> Drop <ArrowRight />{" "}
            {f["3_fall_cases"]} cases
          </div>
          <div className="stack">
            {[f.day4_rise_pct, f.day4_flat_pct, f.day4_fall_pct].map((v, i) => (
              <div
                key={i}
                style={{ width: v + "%" }}
                className={["pos", "", "neg"][i]}
              >
                <span>
                  {["Rise", "Flat", "Fall"][i]}
                  <br />
                  {v}%
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
      <h3>Three-day sequences ending in a sharp drop</h3>
      <div className="grams">
        {mining.m4_3grams.map((r) => (
          <div className="dataLine" key={r.sequence}>
            <span>{r.sequence.replaceAll("->", "→")}</span>
            <i style={{ width: r.count * 2.5 + "%" }} />
            {r.count}× · {pct(r.window_support)}
          </div>
        ))}
      </div>
      <p className="note">
        Bars show occurrences. Percentages show window support.
      </p>
    </>
  );
}
export default function PatternLabSection({
  card,
  lang = "EN",
}: Pick<Selection, "card"> & { lang?: Lang }) {
  const t = UI_TEXT[lang];
  const [tab, change] = useState("Crash warnings"),
    [q, search] = useState("");
  const [only, limit] = useState(false),
    [test, holdout] = useState(true);
  const rules =
    tab === "Crash warnings"
      ? mining.m3_mis_rules.map((r) => ({
          ...r,
          from: r.antecedent,
          to: r.consequent,
          group: (r as { rule_group?: string }).rule_group,
        }))
      : (tab === "Next day" ? mining.m2_predictive : mining.m2_comovement).map(
          (r) => ({
            ...r,
            from: r.antecedents_str,
            to: r.consequents_str,
            group: tab === "Next day" ? "Warning signs" : "These often fall together",
          }),
        );
  const match = (r: (typeof rules)[number]) =>
    (r.from + " " + r.to).includes(card.symbol + "_");
  const relevant = rules.filter(match).length;
  const list = rules
    .filter(
      (r) =>
        (!only || match(r)) &&
        (r.from + " " + r.to + " " + formatRuleToken(r.from) + " " + formatRuleToken(r.to))
          .toLowerCase()
          .includes(q.trim().toLowerCase()),
    )
    .sort((a, b) => Number(match(b)) - Number(match(a)));
  return (
    <Reveal id="patterns">
      <div className="blockSection">
        <div className="heading">
          <h2>{t.patternLab}</h2>
          <Tabs
            items={["Crash warnings", "Co-movement", "Next day", "Sequences"]}
            current={tab}
            change={(v) => {
              change(v);
              limit(false);
              search("");
            }}
          />
        </div>
        {tab === "Sequences" ? (
          <Sequences />
        ) : (
          <>
            <p className="note">
              {tab === "Crash warnings"
                ? "M3 · Same-day associations are labelled 'These often fall together'; only 5-day look-ahead rules are 'Warning signs'."
                : tab === "Next day"
                  ? "M2 · Prior session signals followed by next-day KSE100 outcomes."
                  : "M2 · Signals that occurred in the same session."}{" "}
              {relevant} rules mention {card.symbol}
              {relevant ? ", shown first." : ". Showing the full market."}
            </p>
            <div className="filters">
              <input
                type="search"
                placeholder="Search rules, sectors or symbols"
                aria-label="Search rules"
                value={q}
                onChange={(e) => search(e.target.value)}
              />
              <label>
                <input
                  type="checkbox"
                  checked={only}
                  onChange={() => limit(!only)}
                />{" "}
                {card.symbol} only
              </label>
              <Tabs
                items={["Train", "Test"]}
                current={test ? "Test" : "Train"}
                change={(v) => holdout(v === "Test")}
              />
            </div>
            <RuleFlow list={list} test={test} key={tab + q + only} />
            <div className="rules">
              {list.map((r, i) => {
                const confidence = test ? r.test_confidence : r.confidence;
                return (
                  <div className="rule" key={i}>
                    <div>
                      {r.group && (
                        <div className="text-[11px] text-[#9ea3ae] mb-1">
                          {r.group}
                        </div>
                      )}
                      <strong>{formatRuleToken(r.from)}</strong>
                    </div>
                    <ArrowRight />
                    <strong>{formatRuleToken(r.to)}</strong>
                    <div>
                      <div className="meter">
                        <i style={{ width: pct(confidence) }} />
                      </div>
                      {pct(confidence)} confidence
                    </div>
                    <div>
                      {(test ? r.test_lift : r.lift).toFixed(2)}× lift <br />
                      {pct(test ? r.test_support : r.support, 2)} support
                      {test ? " · " + r.test_cases + " cases" : ""}
                    </div>
                  </div>
                );
              })}
              {!list.length && (
                <p className="note">
                  No matching rules.{" "}
                  <button
                    className="link"
                    onClick={() => {
                      limit(false);
                      search("");
                    }}
                  >
                    Clear filters
                  </button>
                </p>
              )}
            </div>
          </>
        )}
      </div>
    </Reveal>
  );
}
