import * as T from "three";
import { stocks } from "@/lib/market";
const V = T.Vector3;
type Project = (v: T.Vector3) => { x: number; y: number; depth: number };
type Sample = {
  key: string;
  position: T.Vector3;
  color: string;
  weight: number;
};
type Curve = { points: T.Vector3[]; key: string };
type FX = {
  ctx: CanvasRenderingContext2D;
  project: Project;
  elapsed: number;
  nodes: Sample[];
  lines: Curve[];
  key: string;
};
const tau = Math.PI * 2;
export function loop(x: number) {
  return x - Math.floor(x);
}
function particle(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  r: number,
  c: string,
) {
  ctx.fillStyle = c;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, tau);
  ctx.fill();
}
// Deterministic particle phase avoids flicker when swapping symbols or resizing.
export function stardust(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
  t: number,
  yaw: number,
) {
  for (let i = 1; i < 230; i++) {
    const x = loop(i * 0.61803399 + yaw * 0.03 * (1 + (i % 5))) * w;
    const y = loop(i * i * 0.4159 - t * 0.009 * (1 + (i % 3))) * h;
    ctx.globalAlpha = 0.09 + 0.27 * (0.5 + 0.5 * Math.sin(t * 1.5 + i * 7.38));
    ctx.fillStyle = i % 4 ? "#e9e0d4" : "#ffca81";
    ctx.fillRect(x, y, i % 6 === 0 ? 1.6 : 1, 1);
  }
  ctx.globalAlpha = 1;
}
export function stream({ ctx, project, elapsed: t, lines, nodes, key }: FX) {
  for (const { points, key: id } of lines) {
    if (!id) continue;
    const index = nodes.findIndex((n) => n.key === id),
      node = nodes[index];
    const active = key === id;
    const time = loop(t * (0.15 + 0.24 * node.weight) + index * 0.3819);
    const head = time * (points.length - 1);
    const point = (f: number) =>
      project(
        points[Math.floor(f)]
          .clone()
          .lerp(points[Math.min(points.length - 1, Math.ceil(f))], loop(f)),
      );
    const top = point(head),
      tail = point(Math.max(0.01, head - 14));
    const trail = ctx.createLinearGradient(tail.x, tail.y, top.x + 0.01, top.y);
    trail.addColorStop(0, node.color + "00");
    trail.addColorStop(0.85, node.color);
    trail.addColorStop(1, "#fff9ec");
    ctx.beginPath();
    for (let i = Math.max(0, head - 14); i < head; i++) {
      const p = point(i);
      ctx.lineTo(p.x, p.y);
    }
    ctx.lineTo(top.x, top.y);
    ctx.strokeStyle = trail;
    ctx.globalAlpha = Math.min(1, time * 10, (1 - time) * 10);
    ctx.lineWidth = active ? 3 : 1.5;
    ctx.stroke();
    particle(ctx, top.x, top.y, active ? 3 : 1.6, "#fff8ee");
    ctx.globalAlpha = 1;
    ctx.lineWidth = 1;
  }
}
export function drawOrbits({ ctx, project, elapsed: t, nodes, key }: FX) {
  const origin = project(nodes[0].position);
  for (const [i, node] of nodes.entries()) {
    if (!i) continue;
    const point = project(node.position);
    const radius = Math.hypot(node.position.x, node.position.z);
    const isActive = node.key === key;
    ctx.strokeStyle = node.color + (isActive ? "fa" : "35");
    ctx.lineWidth = isActive ? 1.6 : 0.75;
    ctx.beginPath();
    for (let k = 0; k <= 100; k++) {
      const a = (k * tau) / 100;
      const p = project(
        new V(radius * Math.cos(a), node.position.y, radius * Math.sin(a)),
      );
      ctx.lineTo(p.x, p.y);
      if ((k + i) % 6 === 0) {
        const phase = a + (t * 0.48) / radius;
        const v = project(
          new V(
            radius * Math.cos(phase),
            node.position.y,
            radius * Math.sin(phase),
          ),
        );
        ctx.fillStyle = node.color + "a0";
        ctx.fillRect(v.x, v.y, 1.5, 1.5);
      }
    }
    ctx.stroke();
    ctx.strokeStyle = node.color + (isActive ? "cc" : "35");
    ctx.beginPath();
    ctx.moveTo(origin.x, origin.y);
    ctx.lineTo(point.x, point.y);
    ctx.stroke();
    const dt = loop(t * 0.21 + i * 0.137);
    particle(
      ctx,
      origin.x + (point.x - origin.x) * dt,
      origin.y + (point.y - origin.y) * dt,
      1.6,
      node.color,
    );
  }
  ctx.lineWidth = 1;
}
export function clusterRings({ ctx, project, elapsed: t, nodes, key }: FX) {
  const clusters = Array.from(new Set(stocks.map((s) => s.personality)));
  for (const [i, cluster] of clusters.entries()) {
    const group = nodes.filter((n) =>
      stocks.some((s) => s.symbol === n.key && s.personality === cluster),
    );
    if (!group.length) continue;
    const center = group
      .reduce((v, n) => v.add(n.position), new V())
      .divideScalar(group.length);
    const radius =
      Math.max(
        ...group.map((n) =>
          Math.hypot(n.position.x - center.x, n.position.z - center.z),
        ),
      ) + 0.36;
    const on = group.some((n) => n.key === key);
    ctx.beginPath();
    for (let j = 0; j <= 90; j++) {
      const a = (tau * j) / 90,
        mark = project(
          new V(
            center.x + radius * Math.sin(a),
            -3.45,
            center.z + radius * Math.cos(a),
          ),
        );
      ctx.lineTo(mark.x, mark.y);
    }
    ctx.strokeStyle = on ? "#ffdf9c" : "#f6f3df66";
    ctx.stroke();
    ctx.fillStyle = on ? "#ffd17d1f" : "#f5ebd50b";
    ctx.fill();
    for (let j = 0; j < 35; j++) {
      const a = t * 0.7 + i + j * 0.024;
      const mark = project(
        new V(
          center.x + radius * Math.sin(a),
          -3.45,
          center.z + radius * Math.cos(a),
        ),
      );
      ctx.globalAlpha = (j + 1) / 35;
      particle(ctx, mark.x, mark.y, 1.25, on ? "#ffd693" : "#f7efd5");
    }
    ctx.globalAlpha = 1;
    for (const n of group) {
      const rise = loop(t * 0.29 + i * 0.36 + n.position.x);
      const p = project(
        new V(n.position.x, -3.5 + (3.5 + n.position.y) * rise, n.position.z),
      );
      particle(ctx, p.x, p.y, 1.45, n.color);
    }
  }
}
