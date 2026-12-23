import { useEffect, useState, useRef } from "react";
import {
  CalendarDays,
  ChevronDown,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import {
  price,
  summary,
  dateLabel,
  market,
  recent,
  delta,
  Selection,
} from "@/lib/market";
import { Expandable, Reveal, Sheet, Tabs } from "./Controls";

type Row = (typeof market)[number];
const periods: Record<string, number> = {
  "1M": 22,
  "3M": 65,
  "6M": 130,
  "1Y": 250,
  "3Y": 750,
  All: Infinity,
};
const metrics = { close: "Price", ret: "Return", vol20: "Volatility" };
const flags = {
  budget: "Federal budget",
  sbp: "SBP policy",
  imf: "IMF / shock",
  abn15: "IQR 1.5×",
  abn50: "IQR 5×",
};
type Layer = keyof typeof flags;
type Metric = keyof typeof metrics;
const layers = Object.keys(flags) as Layer[];
const cache = new Map<string, Row[]>();

function useHistory(symbol: string) {
  const [, setLoaded] = useState(""),
    [error, setError] = useState("");
  useEffect(() => {
    if (symbol === "KSE100" || cache.has(symbol)) return;
    const controller = new AbortController();
    fetch("/history/" + symbol + ".json", { signal: controller.signal })
      .then((r) => r.json())
      .then(
        (
          data: [
            number,
            number | null,
            number | null,
            number | null,
            number | null,
          ][],
        ) => {
          if (data.length !== market.length) throw Error("Mismatched history");
          const tail = recent[symbol];
          cache.set(
            symbol,
            market.map((day, i) => {
              const [close, ret, sma10, ema10, vol20] = data[i];
              return {
                ...day,
                close,
                ret,
                sma10,
                ema10,
                vol20,
                ...(i >= market.length - tail.length
                  ? tail[i + tail.length - market.length]
                  : {}),
              };
            }),
          );
          setLoaded(symbol);
        },
      )
      .catch(() => {
        if (!controller.signal.aborted) setError(symbol);
      });
    return () => controller.abort();
  }, [symbol]);
  return symbol === "KSE100"
    ? market
    : (cache.get(symbol) ?? (error === symbol ? null : undefined));
}
export default function MarketTimelineChart({
  card,
}: {
  card: Selection["card"];
}) {
  const [period, setPeriod] = useState("3Y"),
    [metric, setMetric] = useState<Metric>("close");
  const [enabled, toggle] = useState<Layer[]>([]),
    [panel, setPanel] = useState(""),
    [sma, SMA] = useState(false),
    [ema, EMA] = useState(false);
  const [hover, inspect] = useState<number | null>(null);
  const [replay, seek] = useState<number | null>(null);
  const [playing, run] = useState(false);
  const [W, width] = useState(960),
    [H, height] = useState(280);
  const area = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const observer = new ResizeObserver(([e]) => {
      width(e.contentRect.width);
      height(e.contentRect.height);
    });
    observer.observe(area.current!);
    return () => observer.disconnect();
  }, []);
  const rows = useHistory(card.symbol),
    data = rows?.slice(-periods[period]) ?? [];

  useEffect(() => {
    seek(null);
    run(false);
    inspect(null);
  }, [card.symbol, period, metric]);
  const cursor = useRef(0);
  cursor.current = replay ?? 0;
  useEffect(() => {
    if (!playing || !data.length) return;
    let handle = 0,
      start = 0,
      prev = 0;
    const from = cursor.current;
    function advance(now: number) {
      if (!start) start = now;
      if (now - prev > 48) {
        const next = Math.min(
          data.length - 1,
          Math.floor(from + ((now - start) * data.length) / 14000),
        );
        seek(next);
        prev = now;
        if (next >= data.length - 1) {
          run(false);
          return;
        }
      }
      handle = requestAnimationFrame(advance);
    }
    handle = requestAnimationFrame(advance);
    return () => cancelAnimationFrame(handle);
  }, [playing, data.length]);
  useEffect(() => {
    if (!playing || !area.current) return;
    const view = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) run(false);
    });
    view.observe(area.current);
    return () => view.disconnect();
  }, [playing]);
  const plots: (Metric | "sma10" | "ema10")[] = [metric];
  if (metric === "close") {
    if (sma) plots.push("sma10");
    if (ema) plots.push("ema10");
  }
  const values = data.flatMap((r) =>
    plots.map((k) => r[k]).filter((n): n is number => n !== null),
  );
  const lo = Math.min(...values),
    hi = Math.max(...values),
    range = hi - lo || 1;
  const x = (i: number) => (i * (W - 77)) / (data.length - 1);
  const y = (n: number) => 15 + ((hi - n) / range) * (H - 55);
  const path = (k: (typeof plots)[number]) =>
    data
      .map((d, i) =>
        d[k] === null
          ? ""
          : (i && data[i - 1][k] !== null ? "L" : "M") +
            x(i).toFixed(1) +
            " " +
            y(d[k]).toFixed(1),
      )
      .join("");
  const line = path(metric),
    last = data.at(-1)?.[metric] ?? 0;
  const color =
    metric === "vol20"
      ? "#ddd"
      : last >= (values[0] ?? 0)
        ? "var(--green)"
        : "var(--red)";
  const tick = (n: number) =>
    metric === "close" ? price(n, n > 10000 ? 0 : 2) : n.toFixed(1) + "%";
  const count = W < 430 ? 3 : W < 620 ? 4 : 8;
  const index = Math.min(replay ?? data.length - 1, data.length - 1);
  const point = data[index];
  const endX = point ? x(index) : 0;
  const endY = point?.[metric];
  const d = hover === null || hover > index ? null : data[hover];
  return (
    <Reveal id="timeline">
      <Expandable>
        <div className="heading chartHeading">
          <div className="flex items-center gap-3">
            <h2>Market timeline</h2>
            <span className="tag">{card.symbol}</span>
          </div>
          <Tabs
            items={Object.keys(periods)}
            current={period}
            change={(v) => {
              inspect(null);
              setPeriod(v);
            }}
          />
        </div>
        <div className="chartNav">
          <label>
            <select
              aria-label="Chart metric"
              value={metric}
              onChange={(e) => setMetric(e.target.value as Metric)}
            >
              {Object.entries(metrics).map(([k, v]) => (
                <option value={k} key={k}>
                  {v}
                </option>
              ))}
            </select>
            <ChevronDown size={14} />
          </label>
          {metric === "close" ? (
            <>
              <button
                className="indicator"
                aria-pressed={sma}
                onClick={() => SMA(!sma)}
              >
                <i />
                SMA 10
              </button>
              <button
                className="indicator"
                aria-pressed={ema}
                onClick={() => EMA(!ema)}
              >
                <i />
                EMA 10
              </button>
            </>
          ) : (
            <span>
              {metric === "ret" ? "Daily change" : "20-day annualized"}
            </span>
          )}
          <button
            className="events"
            onClick={() => setPanel("Pakistan event layer")}
          >
            <CalendarDays size={15} />
            Events {enabled.length ? "(" + enabled.length + ")" : ""}
            <ChevronDown size={13} />
          </button>
        </div>
        <div
          className="chart"
          ref={area}
          tabIndex={0}
          role="group"
          aria-label="Historical chart. Use arrow keys to inspect dates."
          onKeyDown={(e) => {
            if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
              e.preventDefault();
              inspect(
                Math.max(
                  0,
                  Math.min(
                    data.length - 1,
                    (hover ?? data.length - 1) +
                      (e.key === "ArrowLeft" ? -1 : 1),
                  ),
                ),
              );
            }
            if (e.key === "Escape") inspect(null);
          }}
          onBlur={() => inspect(null)}
          onPointerMove={(e) =>
            inspect(
              Math.max(
                0,
                Math.min(
                  data.length - 1,
                  Math.round(
                    ((e.clientX -
                      e.currentTarget.getBoundingClientRect().left) /
                      (W - 77)) *
                      (data.length - 1),
                  ),
                ),
              ),
            )
          }
          onPointerLeave={() => inspect(null)}
        >
          {!data.length ? (
            <span className="loading">
              {rows === null ? "Price history unavailable" : "Loading history…"}
            </span>
          ) : (
            <svg width="100%" height="100%">
              <defs>
                <linearGradient id="wash" x1="0" y1="0" x2="0" y2="1">
                  <stop stopColor={color} stopOpacity=".32" />
                  <stop offset="1" stopColor={color} stopOpacity=".005" />
                </linearGradient>
              </defs>
              {Array.from({ length: 5 }, (_, i) => {
                const n = hi - (i * range) / 4;
                return (
                  <g key={i}>
                    <path
                      d={"M0 " + y(n) + "h" + (W - 77)}
                      stroke="#34363b"
                      strokeDasharray="3 4"
                    />
                    {Math.abs(y(n) - y(endY ?? last)) > 18 && (
                      <text x={W - 65} y={y(n) + 4}>
                        {tick(n)}
                      </text>
                    )}
                  </g>
                );
              })}
              {Array.from({ length: count }, (_, i) => {
                const j = Math.round((i * (data.length - 1)) / (count - 1));
                return (
                  <g key={i}>
                    <path
                      d={"M" + x(j) + " 15V" + (H - 37)}
                      stroke="#22252a"
                      strokeDasharray="3 4"
                    />
                    <text
                      y={H - 10}
                      x={x(j)}
                      textAnchor={i === 0 ? "start" : i === count - 1 ? "end" : "middle"}
                    >
                      {dateLabel(data[j].date)
                        .split(" ")
                        .slice(period === "1M" ? 0 : 1, period === "1M" ? 2 : 3)
                        .join(" ")}
                    </text>
                  </g>
                );
              })}
              <defs>
                <clipPath id="replayWindow">
                  <rect width={Math.max(0, endX) + 1} height={H} />
                </clipPath>
              </defs>
              <g
                key={card.symbol + period + metric}
                clipPath="url(#replayWindow)"
                className={replay === null ? "plotData" : ""}
              >
                <path
                  d={line + " L" + (W - 77) + " " + (H - 35) + " H0Z"}
                  fill="url(#wash)"
                />
                <path
                  d={line}
                  stroke={color}
                  fill="none"
                  strokeWidth="1.7"
                  strokeLinejoin="round"
                />
                {plots.slice(1).map((k) => (
                  <path
                    key={k}
                    d={path(k)}
                    stroke={k === "ema10" ? "#aaa" : "white"}
                    strokeDasharray={k === "ema10" ? "4 3" : undefined}
                    fill="none"
                  />
                ))}
                {data.map(
                  (row, i) =>
                    enabled.some((k) => row[k]) && (
                      <g key={i}>
                        <path
                          d={"M" + x(i) + " 5V" + (H - 35)}
                          stroke={
                            enabled.some((k) => k.startsWith("abn") && row[k])
                              ? "var(--red)"
                              : "#bbb"
                          }
                          opacity={data.length > 1000 ? 0.24 : 0.45}
                          strokeDasharray="2 2"
                        />
                        <circle
                          cx={x(i)}
                          cy={y(row[metric] ?? lo)}
                          r={data.length > 1000 ? 1.8 : 3}
                          fill={
                            enabled.some((k) => k.startsWith("abn") && row[k])
                              ? "var(--red)"
                              : "white"
                          }
                        />
                      </g>
                    ),
                )}
              </g>
              {replay !== null && (
                <line
                  x1={endX}
                  x2={endX}
                  y1={5}
                  y2={H - 36}
                  stroke="#e2d5b970"
                  strokeDasharray="3 4"
                />
              )}
              {endY != null && (
                <>
                  <circle
                    className="chartPulse"
                    cx={endX}
                    cy={y(endY)}
                    r={5}
                    stroke={color}
                    fill="none"
                  />
                  <circle cx={endX} cy={y(endY)} r={3.5} fill={color} />
                  <rect
                    x={W - 72}
                    y={y(endY) - 10}
                    width="72"
                    height="20"
                    rx="2"
                    fill={color}
                  />
                  <text
                    style={{ fill: "#090b0c", fontWeight: 500 }}
                    x={W - 36}
                    y={y(endY) + 4}
                    textAnchor="middle"
                  >
                    {metric === "close" ? price(endY) : tick(endY)}
                  </text>
                </>
              )}
              {d && (
                <g>
                  <path
                    d={"M" + x(hover!) + " 0V" + (H - 32)}
                    stroke="#999"
                    strokeDasharray="4 3"
                  />
                  <circle
                    cx={x(hover!)}
                    cy={y(d[metric] ?? lo)}
                    r={4}
                    fill="white"
                  />
                </g>
              )}
            </svg>
          )}
          {d && (
            <div
              className="tooltip"
              style={
                x(hover!) > W / 2
                  ? { right: W - x(hover!) + 10 }
                  : { left: Math.min(W - 195, x(hover!) + 10) }
              }
            >
              <b>{dateLabel(d.date)}</b>
              {(["close", "ret", "sma10", "ema10", "vol20"] as const).map(
                (k, i) => (
                  <div key={k}>
                    {["Close", "Return", "SMA 10", "EMA 10", "Volatility"][i]}
                    <span>
                      {d[k] === null
                        ? "—"
                        : k === "ret"
                          ? delta(d[k])
                          : price(d[k]) + (k === "vol20" ? "%" : "")}
                    </span>
                  </div>
                ),
              )}
              {layers
                .filter((k) => d[k])
                .map((k) => (
                  <b key={k}>{flags[k]} </b>
                ))}
            </div>
          )}
        </div>
        {point && (
          <div className="replay">
            <button
              aria-label={playing ? "Pause replay" : "Replay timeline"}
              onClick={() => {
                if (!playing && index === data.length - 1) seek(0);
                run(!playing);
                inspect(null);
              }}
            >
              {playing ? (
                <Pause size={13} fill="currentColor" />
              ) : (
                <Play size={13} fill="currentColor" />
              )}
              {playing ? "Pause" : "Replay"}
            </button>
            <input
              type="range"
              aria-label="Replay date"
              min={0}
              max={data.length - 1}
              value={index}
              aria-valuetext={dateLabel(point.date)}
              style={{
                background:
                  "linear-gradient(90deg,var(--porcelain) " +
                  (100 * index) / (data.length - 1) +
                  "%,#33353a 0)",
              }}
              onChange={(e) => {
                run(false);
                seek(+e.target.value);
              }}
            />
            <span>{dateLabel(point.date)}</span>
            <button
              aria-label="Back to latest close"
              title="Back to latest close"
              onClick={() => {
                run(false);
                seek(null);
              }}
            >
              <RotateCcw size={15} />
            </button>
          </div>
        )}
        <div className="chartSummary">
          <span>
            {data.length
              ? dateLabel(data[0].date) + " — " + dateLabel(card.date)
              : ""}
          </span>
          <button className="link" onClick={() => setPanel("Event impact")}>
            Event impact ↗
          </button>
        </div>
        {panel && (
          <Sheet title={panel} close={() => setPanel("")}>
            {panel === "Event impact" ? (
              <>
                <p>
                  KSE100 average absolute moves on event days compared with the
                  historical baseline.
                </p>
                {summary.event_impact.map((r) => (
                  <div className="dataLine" key={r.event}>
                    <span>
                      {r.event} · {r.days} days
                    </span>
                    {r.avg_abs_move_pct}% vs {r.baseline_abs_move_pct}%
                  </div>
                ))}
                <h3 className="mt-5">Recent events</h3>
                {summary.events_recent
                  .slice()
                  .reverse()
                  .map((r, i) => (
                    <p key={i}>
                      {r.date} · {r.note}
                    </p>
                  ))}
              </>
            ) : (
              <>
                <p>
                  Overlay Pakistan market events and KSE100 anomaly flags on{" "}
                  {card.symbol}. Counts reflect the selected window.
                </p>
                {layers.map((k) => (
                  <label className="dataLine" key={k}>
                    <input
                      type="checkbox"
                      checked={enabled.includes(k)}
                      onChange={() =>
                        toggle(
                          enabled.includes(k)
                            ? enabled.filter((v) => v !== k)
                            : [...enabled, k],
                        )
                      }
                    />
                    <span>{flags[k]}</span>
                    {data.filter((r) => r[k]).length}
                  </label>
                ))}
                <button className="solid" onClick={() => setPanel("")}>
                  View timeline
                </button>
              </>
            )}
          </Sheet>
        )}
      </Expandable>
    </Reveal>
  );
}
