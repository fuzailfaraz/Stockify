"use client";
import data from "@/data/predictions.json";

export function DmTag({ steps }: { steps: string }) {
  return (
    <p style={{ margin: "32px auto 8px", maxWidth: 1100, padding: "8px 14px", borderLeft: "4px solid #0f766e", fontSize: 14 }}>
      <strong>Data mining used here:</strong> {steps}
    </p>
  );
}

type Stats = { model: string; features: string; auc: number; matrix: number[]; importance: (string | number)[][] };

function Evaluation({ title, s }: { title: string; s: Stats }) {
  const [tn, fp, fn, tp] = s.matrix;
  return (
    <div>
      <h4>{title}</h4>
      <p>{s.model}, {s.features}. ROC-AUC {s.auc} (0.5 = coin flip, 1 = perfect)</p>
      <table>
        <tbody>
          <tr><th></th><th>Said no</th><th>Said yes</th></tr>
          <tr><th>Actually no</th><td>{tn}</td><td>{fp}</td></tr>
          <tr><th>Actually yes</th><td>{fn}</td><td>{tp}</td></tr>
        </tbody>
      </table>
      <p>Most used inputs: {s.importance.map(([n, v]) => `${n} (${(Number(v) * 100).toFixed(0)}%)`).join(", ")}</p>
    </div>
  );
}

export default function Predictions({ symbol }: { symbol: string }) {
  return (
    <section id="predictions" style={{ maxWidth: 1100, margin: "0 auto", padding: 16 }}>
      <h2>Will it go up or down?</h2>
      <p>1. Collect prices → 2. Clean them → 3. Learn from older days → 4. Test on newer, unseen days.</p>
      <div style={{ display: "grid", gap: 16, gridTemplateColumns: "repeat(auto-fit,minmax(240px,1fr))" }}>
        {([["1", "Next trading day"], ["5", "Next 5 trading days"]] as const).map(([h, title]) => {
          const set = data[h];
          const r = set.rows.find((x) => x.symbol === symbol);
          if (!r) return <p key={h}>{title}: choose an individual stock (the index is not modelled).</p>;
          // rough 95% margin, so small lucky edges are not called a signal
          const reliable = r.accuracy - r.baseline > 1.96 * Math.sqrt(0.25 / r.tests);
          return (
            <div key={h} style={{ border: "1px solid currentColor", borderRadius: 10, padding: 16 }}>
              <h3>{symbol}: {title}</h3>
              <p style={{ fontSize: 28 }}>{!reliable ? "No reliable signal" : r.prob_up >= 0.5 ? "▲ Likely up" : "▼ Likely down"}</p>
              <p>Model’s raw estimate of a rise: {(r.prob_up * 100).toFixed(0)}%</p>
              <p>Past accuracy {(r.accuracy * 100).toFixed(1)}% vs simple guess {(r.baseline * 100).toFixed(1)}% ({r.tests} test days)</p>
              <p>{set.model} · data up to {r.date}</p>
            </div>
          );
        })}
      </div>
      <details>
        <summary>How good are these models? (all stocks together)</summary>
        {(["1", "5"] as const).map((h) => (
          <div key={h}>
            <Evaluation title={`Up or down, ${h}-day`} s={data[h]} />
            <Evaluation title={`Large move either way, ${h}-day`} s={data[h].big} />
          </div>
        ))}
      </details>
      <p><a href="/methodology/">Read the methodology</a></p>
      <p>Educational project, not financial advice.</p>
    </section>
  );
}
