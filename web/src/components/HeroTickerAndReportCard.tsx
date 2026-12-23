import { useEffect, useState } from "react";
import {
  AnimatePresence,
  motion,
  useSpring,
  useTransform,
} from "framer-motion";
import {
  ArrowDownRight,
  ArrowUpRight,
  ArrowRight,
  Activity,
  ShieldCheck,
  ChartNoAxesColumn,
} from "lucide-react";
import {
  Selection,
  price,
  delta,
  tone,
  pct,
  names,
  summary,
  market,
  recent,
} from "@/lib/market";
import { UI_TEXT } from "@/lib/i18n";
import { usePlayback } from "./Playback";
import { Sheet, Tabs } from "./Controls";
import { MarketTerrain3D } from "./Visuals";

export function NumberRoll({ n, d = 2 }: { n: number; d?: number }) {
  const spring = useSpring(n, { stiffness: 180, damping: 27 });
  const reduced = !usePlayback().running;
  const value = useTransform(spring, (v) => price(v, d));
  useEffect(() => {
    if (reduced) spring.jump(n);
    else spring.set(n);
  }, [n, reduced, spring]);
  return <motion.span>{value}</motion.span>;
}

function MiniTrace({ symbol }: { symbol: string }) {
  const prices = (recent[symbol] ?? market).slice(-60).map((x) => x.close);
  const min = Math.min(...prices),
    max = Math.max(...prices),
    end = prices.at(-1)!;
  const points = prices
    .map((p, i) =>
      [(i * 120) / 59, 42 - (39 * (p - min)) / (max - min || 1)].join(","),
    )
    .join(" L");
  return (
    <svg
      className={"quoteTrace " + tone(end - prices[0])}
      viewBox="0 0 126 50"
      key={symbol}
      aria-label="60-session price trace"
      role="img"
    >
      <title>60-session price trace</title>
      <defs>
        <linearGradient id="miniFill" x1="0" x2="0" y1="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".24" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={"M" + points + " L120 50 H0 Z"} fill="url(#miniFill)" />
      <path
        d={"M" + points}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <circle
        cx={120}
        cy={42 - (39 * (end - min)) / (max - min || 1)}
        r={2.7}
        fill="currentColor"
      />
    </svg>
  );
}
function Dial({
  value,
  label,
  tone,
  caption,
  unavailable = false,
}: {
  value: number;
  label: string;
  tone: string;
  caption: string;
  unavailable?: boolean;
}) {
  const { running } = usePlayback();
  const displayVal = unavailable ? 0 : value;
  const turn = 244 * displayVal - 122;
  const ease = [0.2, 0.8, 0.15, 1] as const;
  return (
    <div className={"dial " + tone}>
      <span>{label}</span>
      <div className="instrument">
        <svg viewBox="0 0 156 113" aria-hidden>
          {Array.from({ length: 49 }, (_, i) => (
            <line
              key={i}
              x1="78"
              x2="78"
              y1="5"
              y2={i % 4 === 0 ? 15 : 11}
              stroke={!unavailable && i / 48 <= displayVal ? "currentColor" : "#484a4f"}
              strokeWidth="1.55"
              transform={"rotate(" + ((i * 244) / 48 - 122) + " 78 77)"}
            />
          ))}
          <g transform="rotate(148 78 77)">
            <circle
              cx="78"
              cy="77"
              r="56"
              pathLength="360"
              stroke="#2c2d31"
              strokeWidth="5"
              strokeDasharray="244 360"
              fill="none"
            />
            {!unavailable && (
              <motion.circle
                className="dialSweep"
                cx="78"
                cy="77"
                r="56"
                pathLength="360"
                stroke="currentColor"
                strokeWidth="5"
                strokeDasharray="244 360"
                initial={false}
                animate={{ strokeDashoffset: 244 * (1 - displayVal) }}
                transition={{ duration: running ? 0.9 : 0, ease }}
                fill="none"
              />
            )}
          </g>
          {!unavailable && (
            <g
              className="needle"
              style={{
                transformOrigin: "78px 77px",
                transform: "rotate(" + turn + "deg)",
              }}
            >
              <path d="M78 16 L82 27 H74Z" fill="#fff6db" />
            </g>
          )}
        </svg>
        <strong>
          {unavailable ? (
            "—"
          ) : (
            <>
              <NumberRoll n={value * 100} d={1} />
              <small>%</small>
            </>
          )}
        </strong>
      </div>
      <b className="dialCaption">{caption}</b>
    </div>
  );
}

export default function HeroTickerAndReportCard(props: Selection) {
  const { card: c, lang = "EN", setLang } = props;
  const [localLang, setLocalLang] = useState<"EN" | "UR">("EN"),
    [details, show] = useState(false);
  const activeLang = setLang ? lang : localLang;
  const ur = activeLang === "UR";
  const t = UI_TEXT[activeLang];
  const dirGated = c.direction_call === "No clear signal";
  const crashGated = c.crash_watch_5d === "No reliable estimate";
  const up = c.direction_prob_up >= 0.5,
    prob = up ? c.direction_prob_up : 1 - c.direction_prob_up;
  const [adv, dec] = c.sector_breadth.match(/\d+/g) ?? [];
  const Arrow =
    c.ret_pct > 0 ? ArrowUpRight : c.ret_pct < 0 ? ArrowDownRight : ArrowRight;
  const riskShort = c.color_label.split(" /")[0];
  return (
    <section id="overview">
      <MarketTerrain3D {...props} />
      <article id="report-card">
        <div className="heading">
          <h2>{t.reportCard}</h2>
          <Tabs
            items={["EN", "Roman Urdu"]}
            current={ur ? "Roman Urdu" : "EN"}
            change={(v) => {
              const next = v === "Roman Urdu" ? "UR" : "EN";
              if (setLang) setLang(next);
              else setLocalLang(next);
            }}
          />
        </div>
        <div className="quote">
          <MiniTrace symbol={c.symbol} />
          <span className="traceLabel">60D</span>
          <div className="flex items-center gap-3">
            <h1 title={names[c.symbol]}>{c.symbol}</h1>
            <span className={"risk " + c.color}>
              <i className="dot" />
              {t.risks[riskShort] ?? riskShort}
            </span>
          </div>
          <div className="quoteLine">
            <NumberRoll n={c.close} />
            <span className={tone(c.ret_pct)}>
              <Arrow size={16} />
              {delta(c.ret_pct)}
            </span>
          </div>
        </div>
        <div className="gauges">
          <Dial
            value={prob}
            tone={dirGated ? "YELLOW" : up ? "pos" : "neg"}
            label={t.nextDayDir}
            caption={dirGated ? t.noClearSignal : up ? t.directionUp : t.directionDown}
            unavailable={dirGated}
          />
          <Dial
            value={c.crash_prob_5d}
            tone={crashGated ? "YELLOW" : c.crash_prob_5d > 0.5 ? "neg" : "YELLOW"}
            label={t.crashWatch5d}
            caption={crashGated ? t.noReliableEstimate : c.crash_watch_5d}
            unavailable={crashGated}
          />
        </div>
        <div className="facts" key={c.symbol}>
          <div>
            <Activity />
            {t.marketMood}
            <b>{t.moods[c.mood_today] ?? c.mood_today}</b>
          </div>
          <div>
            <ChartNoAxesColumn />
            {t.sectorBreadth}
            <b>
              <span className="pos">{adv} ↑</span>　
              <span className="neg">{dec} ↓</span>
            </b>
          </div>
          <div>
            <ShieldCheck />
            {t.modelTrust}
            <b>
              {t.tiers[c.trust_tier] ?? c.trust_tier} · {pct(c.trust_hit_rate ?? 0)} {t.hitLabel}
            </b>
          </div>
        </div>
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            lang={ur ? "ur-Latn" : "en"}
            key={activeLang + c.symbol}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.14 }}
          >
            {ur
              ? c.roman_urdu
              : c.twin_days_summary
                  .replace(/ ?\(worst:.*/, "")
                  .replace("rose next day", "rose the next day") + "."}
          </motion.p>
        </AnimatePresence>
        <button
          className="link flex gap-2 items-center"
          onClick={() => show(true)}
        >
          {t.signalBreakdown}{" "}
          <ArrowRight size={15} />
        </button>
      </article>
      {details && (
        <Sheet
          title={c.symbol + " · " + t.signalBreakdown}
          close={() => show(false)}
        >
          <h3>
            {names[c.symbol]} · {c.personality}
          </h3>
          <p>
            {ur ? c.roman_urdu : c.direction_call + "."} {c.why}
          </p>
          <p>{c.twin_days_summary}</p>
          <h3>{t.modelTrust} · {t.tiers[c.trust_tier] ?? c.trust_tier}</h3>
          <p>
            {pct(c.trust_hit_rate ?? 0, 2)} hit rate against a{" "}
            {pct(c.trust_baseline ?? 0, 2)} baseline over {c.trust_cases} cases.{" "}
            {dirGated
              ? "Direction signal gated: did not beat validation baseline."
              : `Estimated probability of a rise is ${pct(c.direction_prob_up, 2)}.`}
          </p>
          <p>
            {t.crashWatch5d} ·{" "}
            {crashGated
              ? t.noReliableEstimate
              : `${pct(c.crash_prob_5d, 2)} (${c.crash_watch_5d})`}
            <br />
            {c.abnormal_today}
            <br />
            {c.sector_breadth}
          </p>
          <h3>Sector breadth at close</h3>
          {summary.latest_sectors.map((s) => (
            <div key={s.sector_code} className="dataLine">
              <span>{s.sector_name}</span>
              <span className="pos">{s.n_adv} ↑</span>
              <span className="neg">{s.n_dec} ↓</span>
            </div>
          ))}
          <details>
            <summary>Historical sector groups</summary>
            {summary.sector_stats.map((s) => (
              <div className="dataLine" key={s.sector}>
                <span>{s.sector}</span>
                {s.volatility_pct.toFixed(2)}% volatility
              </div>
            ))}
          </details>
          <p>{c.disclaimer}</p>
        </Sheet>
      )}
    </section>
  );
}
