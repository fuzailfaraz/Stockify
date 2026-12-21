import { useState } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { motion } from "framer-motion";
import { pct } from "@/lib/market";
import type { ModelComparisonRow } from "@/lib/types";
import { usePlayback } from "./Playback";

type Rule = {
  from: string;
  to: string;
  confidence: number;
  test_confidence: number;
  lift: number;
  test_lift: number;
  test_cases: number;
};
const clean = (text: string) =>
  text
    .replace(/\b[YT]_/g, "")
    .replace(/Sec([A-Z])/g, "$1")
    .replaceAll("_", " ")
    .replaceAll("BigDrop", "big drop")
    .replaceAll("BigRise", "big rise");
const direction = (s: string) =>
  /Drop/.test(s) ? "neg" : /Rise/.test(s) ? "pos" : "";
export function RuleFlow({ list, test }: { list: Rule[]; test: boolean }) {
  const [slot, select] = useState(0);
  if (!list.length) return null;
  const i = slot % list.length;
  const rule = list[i];
  const sources = rule.from.split(/, | \+ /);
  const v = test ? rule.test_confidence : rule.confidence;
  const lift = test ? rule.test_lift : rule.lift;
  const tint = direction(rule.to);
  return (
    <div className="relation">
      <div className="relationTop">
        <h3>Rule explorer</h3>
        <span className="micro">{test ? "Test" : "Train"}</span>
        <div>
          <button
            className="icon"
            aria-label="Previous rule"
            onClick={() => select((i + list.length - 1) % list.length)}
          >
            <ArrowLeft />
          </button>
          {i + 1} / {list.length}
          <button
            className="icon"
            aria-label="Next rule"
            onClick={() => select((i + 1) % list.length)}
          >
            <ArrowRight />
          </button>
        </div>
      </div>
      <div className="web" key={rule.from + rule.to}>
        <div className="nodes">
          {sources.map((s, k) => (
            <div key={k} className={direction(s)}>
              <span>{clean(s)}</span>
              <i />
            </div>
          ))}
        </div>
        <div className="conduit">
          <svg
            viewBox="0 0 500 190"
            width="100%"
            height="100%"
            preserveAspectRatio="none"
            aria-hidden
          >
            {sources.map((s, k) => {
              const y = (190 * (k + 0.5)) / sources.length;
              return (
                <g key={k} className={direction(s)}>
                  {[-1, 0, 1].map((j) => {
                    const path =
                      "M0 " +
                      y +
                      " C 120 " +
                      (y + j * 52) +
                      " 125 " +
                      (95 - j * 33) +
                      " 250 95";
                    return (
                      <g key={j}>
                        <path
                          d={path}
                          stroke="currentColor"
                          opacity={j === 0 ? 0.68 : 0.26}
                          strokeWidth={j === 0 ? 1.7 : 1}
                        />
                        <path
                          d={path}
                          pathLength={100}
                          stroke="currentColor"
                          className="flowLight"
                          style={{ animationDelay: j * 0.58 + "s" }}
                          strokeWidth={j === 0 ? 3 : 1.8}
                        />
                      </g>
                    );
                  })}
                </g>
              );
            })}
            {[-2, -1, 0, 1, 2].map((j) => {
              const path =
                "M250 95 C350 " +
                (95 + j * 36) +
                " 420 " +
                (95 + j * 29) +
                " 500 95";
              return (
                <g key={j} className={tint}>
                  <path
                    d={path}
                    stroke="currentColor"
                    strokeWidth={1 + v}
                    opacity={0.62 - Math.abs(j) * 0.15}
                  />
                  <path
                    d={path}
                    pathLength={100}
                    stroke="currentColor"
                    className="flowLight"
                    style={{ animationDelay: j * 0.3 + "s" }}
                    strokeWidth={2 + v}
                  />
                </g>
              );
            })}
          </svg>
          <div className="ruleCore">
            <svg viewBox="0 0 104 104" aria-hidden>
              <circle
                cx="52"
                cy="52"
                r="50"
                fill="none"
                stroke="#b8b4ad"
                strokeDasharray="1 4"
              />
              <circle
                cx="52"
                cy="52"
                r="44"
                fill="none"
                strokeWidth="3"
                stroke="#343539"
              />
              <circle
                cx="52"
                cy="52"
                r="44"
                fill="none"
                pathLength={100}
                strokeWidth="3"
                stroke="currentColor"
                strokeDasharray={v * 100 + " 100"}
                transform="rotate(-90 52 52)"
              />
            </svg>
            <b>{pct(v)}</b>
            <small>Confidence</small>
          </div>
        </div>
        <div className="nodes">
          <div className={tint}>
            <i />
            <span>{clean(rule.to)}</span>
          </div>
        </div>
      </div>
      <div className="relationStats">
        <span>{sources.length > 1 ? "Combined signals" : "Signal"}</span>
        <b>{lift.toFixed(2)}× lift</b>
        <span>
          {test ? rule.test_cases + " test cases" : "Training sample"}
        </span>
      </div>
    </div>
  );
}
const measures = ["Accuracy", "Precision", "Recall", "Test F1", "CV F1"];
function shape(row: ModelComparisonRow) {
  return [
    row.test_acc,
    row.test_prec_1,
    row.test_recall_1,
    row.test_macro_f1,
    row.cv_train_macro_f1,
  ];
}
function xy(i: number, r: number) {
  const a = (i * Math.PI * 2) / 5;
  return [186 + r * Math.sin(a), 147 - r * Math.cos(a)].map(
    (n) => Math.round(n * 1000) / 1000,
  );
}
function polygon(scores: number[]) {
  return scores.map((v, i) => xy(i, v * 113).join(",")).join(" ");
}
export function ModelPlot({ rows }: { rows: ModelComparisonRow[] }) {
  const [chosen, choose] = useState(0);
  const active = rows[chosen] ?? rows[0];
  const values = shape(active);
  const baseline = rows.find((r) => r.model.includes("Majority"))!;
  const maxCost = Math.max(...rows.map((r) => r.test_cost));
  const { running } = usePlayback();
  return (
    <div className="modelPlot">
      <div className="radar">
        <svg
          viewBox="0 0 372 292"
          aria-label={
            "Performance of " + active.model + " versus majority baseline"
          }
        >
          {[1, 0.8, 0.6, 0.4, 0.2].map((r) => (
            <polygon
              key={r}
              points={polygon(Array(5).fill(r))}
              fill="#b7ae9610"
              stroke="#c7c6c32e"
            />
          ))}
          {measures.map((name, i) => {
            const [x, y] = xy(i, 113),
              [tx, ty] = xy(i, 136);
            return (
              <g key={name}>
                <line
                  x1={186}
                  y1={147}
                  x2={x}
                  y2={y}
                  stroke="#ffffff35"
                  strokeDasharray="2 4"
                />
                <text
                  x={tx}
                  y={ty}
                  textAnchor="middle"
                  fill="#b8bbc2"
                  fontSize={11}
                >
                  {name}
                </text>
                <text
                  x={tx}
                  y={ty + 15}
                  textAnchor="middle"
                  fill="#fff"
                  fontSize={12}
                >
                  {pct(values[i])}
                </text>
              </g>
            );
          })}
          <polygon
            points={polygon(shape(baseline))}
            stroke="#f3efdf94"
            strokeDasharray="4 4"
            fill="none"
          />
          <motion.polygon
            initial={false}
            animate={{ points: polygon(values) }}
            transition={{ duration: running ? 0.62 : 0 }}
            fill="#e9d1a536"
            stroke="#edd8b1"
            strokeWidth="2"
          />
          {values.map((v, i) => {
            const [cx, cy] = xy(i, v * 113);
            return (
              <motion.circle
                key={i}
                initial={false}
                animate={{ cx, cy }}
                transition={{ duration: running ? 0.62 : 0 }}
                r={3.7}
                fill="#fbe4ba"
                stroke="#121213"
              />
            );
          })}
        </svg>
        <div className="radarKey">
          <span>{active.model.split(" (")[0]}</span>
          <span>Baseline</span>
        </div>
      </div>
      <div className="ranking">
        <h3>Test cost by model</h3>
        <p className="note">
          Select a model to compare scores. Lower cost is better.
        </p>
        {rows.map((row, i) => (
          <button
            key={row.model}
            onClick={() => choose(i)}
            onFocus={() => choose(i)}
            aria-pressed={active === row}
          >
            <span>{row.model}</span>
            <div className="costBar">
              <div style={{ width: (100 * row.test_fp) / maxCost + "%" }} />
              <div style={{ width: (300 * row.test_fn) / maxCost + "%" }} />
            </div>
            <b>{row.test_cost}</b>
          </button>
        ))}
        <div className="costLegend">
          <span>False alarms</span>
          <span>Missed positives × 3</span>
        </div>
      </div>
    </div>
  );
}
