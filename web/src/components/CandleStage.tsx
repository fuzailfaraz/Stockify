"use client";
import { useRef, useState, useEffect } from "react";
import prices from "@/data/candles.json";
import { dateLabel, market, price } from "@/lib/market";
import { PlaybackButton, usePlayback } from "./Playback";
import { RotateCcw } from "lucide-react";

type Pair = [number, number];
const dates = market.slice(-64).map((d) => dateLabel(d.date));
export default function CandleStage({ symbol }: { symbol: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { running } = usePlayback();
  const run = useRef(running);
  run.current = running;
  const [rate, setRate] = useState(1),
    speed = useRef(rate);
  speed.current = rate;
  const [restart, reset] = useState(0);
  const [day, setDay] = useState(36);
  const bars = prices[symbol as keyof typeof prices];
  useEffect(() => {
    const el = canvas.current!,
      ctx = el.getContext("2d")!;
    const average = bars.map(
      (_, i) => bars.slice(i - 4, i + 1).reduce((s, b) => s + b[3], 0) / 5,
    );
    const volume = Math.max(1, ...bars.map((b) => b[4]));
    let W = 0,
      H = 0,
      t = 0,
      last = 0,
      frame = 0,
      visible = false,
      dirty = true,
      drag = false,
      start = 0,
      angle = 0,
      over = -1,
      previous = 36;
    const resize = new ResizeObserver(() => {
      W = el.clientWidth;
      H = el.clientHeight;
      const dpr = Math.min(2, devicePixelRatio);
      el.width = W * dpr;
      el.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dirty = true;
    });
    resize.observe(el);
    const watch = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      last = 0;
      dirty = true;
    });
    watch.observe(el);
    let targets: Pair[] = [];
    const stroke = (points: Pair[], color: string, size = 1) => {
      ctx.beginPath();
      points.forEach(([x, y]) => ctx.lineTo(x, y));
      ctx.strokeStyle = color;
      ctx.lineWidth = size;
      ctx.stroke();
    };
    const face = (vertices: Pair[], color: CanvasGradient | string) => {
      ctx.beginPath();
      vertices.forEach(([x, y]) => ctx.lineTo(x, y));
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = "#ffffff2e";
      ctx.lineWidth = 0.65;
      ctx.stroke();
    };
    function draw(now: number) {
      frame = requestAnimationFrame(draw);
      if (!visible || !W || !H || document.hidden) return;
      const move = run.current && !drag && over < 0;
      if (!move && !dirty) {
        last = now;
        return;
      }
      if (!dirty && now - last < 22) return;
      const dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
      last = now;
      dirty = false;
      if (move) t += dt * speed.current;
      const count = W < 490 ? 12 : 17;
      const position = restart
        ? (t * 1.42) % (60 - count)
        : (32 - count + t * 1.42) % (60 - count);
      const offset = position + 4;
      const index = Math.floor(offset) + count;
      const phase = offset % 1;
      const selected = over < 0 ? index : over;
      if (previous !== selected) {
        previous = selected;
        setDay(selected);
      }
      const sample = bars.slice(Math.floor(offset), index + 1);
      const bounds = (rows: number[][]) => [
        Math.min(...rows.map((b) => b[2])),
        Math.max(...rows.map((b) => b[1])),
      ];
      const a = bounds(sample),
        b = bounds(bars.slice(Math.floor(offset) + 1, index + 2));
      const low = a[0] + (b[0] - a[0]) * phase,
        high = a[1] + (b[1] - a[1]) * phase;
      const height = (n: number) =>
        H * (0.29 + (0.56 * (n - low)) / Math.max(0.01, high - low));
      const yaw = 0.43 + 0.18 * Math.sin(t * 0.68) + angle;
      const tilt = 0.26 + 0.07 * Math.sin(0.9 * t);
      const step = (W * 0.8) / count;
      // Perspective camera looking down at the price plane and the volume floor.
      function project(x: number, y: number, z = 0): Pair {
        const depth = -x * Math.tan(yaw) + z * Math.cos(yaw);
        const k = 1 / (1 - depth / (W * 4.7));
        return [
          W * 0.52 + (x + z * Math.sin(yaw)) * k,
          H * 0.51 + (H * 0.51 - y + (z * Math.cos(yaw) - x * Math.tan(yaw) * 0.31) * tilt) * k,
        ];
      }
      function box(
        x: number,
        lo: number,
        hi: number,
        width: number,
        depth: number,
        c: string[],
        z = 0,
      ) {
        const left = x - width / 2,
          right = x + width / 2;
        const front = z + depth / 2,
          back = z - depth / 2;
        const A = project(left, hi, front),
          B = project(right, hi, front),
          C = project(right, lo, front),
          D = project(left, lo, front),
          E = project(left, hi, back),
          F = project(right, hi, back),
          G = project(left, lo, back);
        const fill = ctx.createLinearGradient(A[0], A[1], C[0], C[1] + 0.5);
        fill.addColorStop(0, c[0]);
        fill.addColorStop(0.5, c[1]);
        fill.addColorStop(1, c[2]);
        face([A, D, G, E], c[3]);
        face([A, B, C, D], fill);
        face([A, B, F, E], c[4]);
        stroke([D, A, B], c[4], 1);
      }
      ctx.clearRect(0, 0, W, H);
      ctx.lineJoin = "round";
      const floor = H * 0.175;
      for (let j = -10; j < 10; j++)
        stroke(
          [project(-W, floor, j * step), project(W, floor, j * step)],
          "#cec3a720",
        );
      for (let i = -8; i <= count + 9; i++) {
        const x = (i - count / 2 - phase) * step;
        stroke(
          [project(x, floor, -step * 10), project(x, floor, step * 8)],
          "#cec3a71c",
        );
        stroke(
          [project(x, floor, -step * 4), project(x, H * 1.25, -step * 4)],
          "#c9bfa414",
        );
      }
      for (let i = 0; i < 12; i++)
        stroke(
          [
            project(-W, floor + H * 0.095 * i, -step * 4),
            project(W, floor + H * 0.095 * i, -step * 4),
          ],
          "#cbc6b616",
        );
      const green = ["#a7ffe2", "#2de2a3", "#00a57d", "#00644e", "#c0ffdd"];
      const red = ["#ffb395", "#ff6555", "#d22f29", "#871d22", "#ffd0bb"];
      targets = [];
      const path: Pair[] = [];
      for (let i = index; i >= Math.floor(offset); i--) {
        const [open, top, bottom, close, vol] = bars[i];
        const x = (i - offset - count / 2) * step;
        const c = close >= open ? green : red;
        const progress = i === index ? Math.min(1, phase * 1.9) : 1;
        const y = height(open),
          end = y + (height(close) - y) * progress;
        const hi = Math.max(y, end) + 1,
          lo = Math.min(y, end) - 1;
        const mid = project(x, (hi + lo) / 2);
        targets.push([mid[0], i]);
        ctx.globalAlpha =
          i === Math.floor(offset)
            ? 1 - phase
            : i === index
              ? Math.min(1, phase * 6)
              : 1;
        const base = project(x, floor);
        const reflection = ctx.createRadialGradient(
          ...base,
          0,
          ...base,
          step * 1.45,
        );
        reflection.addColorStop(0, c[1] + "52");
        reflection.addColorStop(1, c[1] + "00");
        ctx.fillStyle = reflection;
        ctx.fillRect(
          base[0] - step * 1.5,
          base[1] - step * 1.5,
          step * 3,
          step * 3,
        );
        if (i === selected) {
          ctx.setLineDash([3, 4]);
          stroke([project(x, floor), project(x, H * 0.97)], "#fff4d9aa");
          ctx.setLineDash([]);
        }
        box(
          x,
          y + (height(bottom) - y) * progress - 1,
          y + (height(top) - y) * progress + 1,
          step * 0.08,
          step * 0.09,
          c,
        );
        box(x, lo, hi, step * 0.57, step * 0.53, c);
        ctx.globalAlpha *= 0.58;
        box(
          x,
          floor,
          floor + 1 + H * 0.135 * (vol / volume) * progress,
          step * 0.55,
          step * 0.48,
          c,
          step * 1.35,
        );
        ctx.globalAlpha = 1;
        path.push(project(x, height(average[i]), step * 0.64));
      }
      path.reverse();
      ctx.shadowBlur = 9;
      ctx.shadowColor = "#ffbc57";
      stroke(path, "#ffd381", 2);
      ctx.shadowBlur = 0;
      const n = (t * 3.8) % (path.length - 1),
        j = Math.floor(n);
      const [px, py] = path[j].map(
        (v, k) => v + (path[j + 1][k] - v) * (n - j),
      );
      ctx.fillStyle = "#ffedbd";
      ctx.shadowColor = "#ffbc57";
      ctx.shadowBlur = 14;
      ctx.beginPath();
      ctx.arc(px, py, 3.6, 0, 7);
      ctx.fill();
      ctx.shadowBlur = 0;
    }
    el.onpointerdown = (e) => {
      drag = true;
      start = e.clientX;
      el.setPointerCapture(e.pointerId);
    };
    el.onpointermove = (e) => {
      if (drag) {
        angle = Math.max(
          -0.21,
          Math.min(0.25, angle + (e.clientX - start) * 0.005),
        );
        start = e.clientX;
        over = -1;
      } else if (targets.length) {
        const [x, i] = targets
          .slice()
          .sort(
            (a, b) => Math.abs(e.offsetX - a[0]) - Math.abs(e.offsetX - b[0]),
          )[0];
        over = Math.abs(e.offsetX - x) < W * 0.04 ? i : -1;
      }
      dirty = true;
    };
    el.onpointerleave =
      el.onpointercancel =
      el.onpointerup =
        () => {
          drag = false;
          over = -1;
          dirty = true;
        };
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      watch.disconnect();
      resize.disconnect();
    };
  }, [bars, restart]);
  const row = bars[day];
  return (
    <div className="candles">
      <div className="candleRead">
        <strong>{symbol}</strong>
        <span>{dates[day]}</span>
        <b className={row[3] >= row[0] ? "pos" : "neg"}>{price(row[3])}</b>
      </div>
      <canvas
        ref={canvas}
        aria-label={
          symbol +
          " historical candlestick replay. Drag to rotate or hover to inspect."
        }
      />
      <div className="candleMeta">
        {["Open", "High", "Low", "Close"].map((k, i) => (
          <span key={k}>
            {k} <b>{price(row[i])}</b>
          </span>
        ))}
      </div>
      <div className="plotFoot">
        <span>
          <i /> 5-day average
        </span>
        <div className="tools">
          <PlaybackButton />
          <button
            className="icon"
            title="Replay speed"
            onClick={() => setRate(rate === 1 ? 2 : rate === 2 ? 0.5 : 1)}
          >
            {rate}×
          </button>
          <button
            className="icon"
            title="Restart replay"
            onClick={() => reset(restart + 1)}
          >
            <RotateCcw />
          </button>
        </div>
      </div>
    </div>
  );
}
