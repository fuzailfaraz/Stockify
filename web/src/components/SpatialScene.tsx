"use client";
import * as T from "three";
import { useEffect, useRef } from "react";
import { riskColors, Selection, stocks, terrain, twins } from "@/lib/market";

import { buildTerrain, orbitalPosition } from "./Landscape";
import {
  stardust,
  stream,
  clusterRings,
  drawOrbits,
  loop,
} from "./SceneMotion";
import { usePlayback } from "./Playback";
export type SceneProps = Selection & {
  mode: "terrain" | "orbit" | "cube" | "twins";
  active?: string;
  filter?: string;
  hover?: (key: string) => void;
  view: { zoom: number; reset: number };
};
type Node3 = {
  key: string;
  position: T.Vector3;
  color: string;
  speed: number;
  weight: number;
};
const V = T.Vector3;
function makeNodes({ mode, card, filter }: SceneProps): Node3[] {
  if (mode === "twins") {
    const rows = twins(card.symbol),
      max = Math.max(...rows.map((d) => Math.abs(d.next_ret)), 0.001);
    return rows.map((d, i) => ({
      key: d.date,
      position: new V(4.6, (d.next_ret / max) * 3.6, 6 * (i / 19 - 0.5)),
      color:
        d.next_ret > 0
          ? riskColors.GREEN
          : d.next_ret < 0
            ? riskColors.RED
            : "#aaaaaa",
      speed: 0,
      weight: 1 / (1 + d.distance),
    }));
  }
  if (mode === "cube")
    return stocks
      .filter((s) => filter === "All" || s.personality === filter)
      .map((s) => ({
        key: s.symbol,
        position: new V(
          (s.beta_kse100 - 1.04) * 6,
          (s.avg_ret_ann - 0.25) * 13,
          (0.37 - s.volatility_ann) * 20,
        ),
        color:
          riskColors[terrain.find((d) => d.symbol === s.symbol)!.card.color],
        speed: 0,
        weight: 1,
      }));
  return terrain.map((s) => ({
    key: s.symbol,
    position:
      mode === "orbit"
        ? orbitalPosition(s.symbol)
        : new V(
            (s.beta_kse100 - 1.04) * 6.5,
            0.6 + s.avg_ret_ann * 6.9,
            (0.355 - s.volatility_ann) * 22,
          ),
    color: riskColors[s.card.color],
    speed: 0.9 + 3 * s.card.crash_prob_5d,
    weight: 1,
  }));
}

export default function SpatialScene(props: SceneProps) {
  const { running } = usePlayback();
  const play = useRef(false);
  play.current = running;
  const root = useRef<HTMLDivElement>(null),
    latest = useRef(props);
  latest.current = props;
  const { mode, filter, card } = props,
    twinSymbol = mode === "twins" ? card.symbol : "";
  useEffect(() => {
    const host = root.current!,
      land = mode === "terrain",
      orbit = mode === "orbit",
      fan = mode === "twins";
    const nodes = makeNodes(latest.current);
    // All painters use the same camera and world coordinates for hit testing.

    const scene = new T.Scene(),
      camera = new T.OrthographicCamera(-7, 7, 5, -5, 0.1, 100);
    const canvas = document.createElement("canvas"),
      overlay = document.createElement("canvas");
    host.append(canvas, overlay);
    const ctx = overlay.getContext("2d")!;
    let renderer: T.WebGLRenderer | undefined;
    try {
      const context = canvas.getContext("webgl2", {
        alpha: true,
        antialias: true,
      });
      if (context)
        renderer = new T.WebGLRenderer({
          canvas,
          context,
          alpha: true,
          antialias: true,
        });
    } catch {
      /* The software painter uses the same camera and world geometry. */
    }
    let lost = false;
    canvas.addEventListener("webglcontextlost", (e) => {
      e.preventDefault();
      lost = true;
      canvas.hidden = true;
      dirty = true;
    });
    canvas.addEventListener("webglcontextrestored", () => {
      lost = false;
      canvas.hidden = false;
      dirty = true;
    });
    const surface = land ? buildTerrain(scene, nodes) : null;
    const height = surface?.at;
    const lines: {
      points: T.Vector3[];
      line: T.Line<T.BufferGeometry, T.LineBasicMaterial>;
      key: string;
    }[] = [];
    function path(
      points: T.Vector3[],
      color = "#62676d",
      opacity = 0.55,
      key = "",
    ) {
      const line = new T.Line(
        new T.BufferGeometry().setFromPoints(points),
        new T.LineBasicMaterial({ color, transparent: true, opacity }),
      );
      scene.add(line);
      lines.push({ points, line, key });
    }
    const origin = new V(-4.6, 0, 0);
    if (fan) {
      path([origin, new V(5, 0, 0)]);
      for (let k = 1; k <= 8; k++) {
        const radius = 0.6 + k * 0.47;
        path(
          Array.from(
            { length: 101 },
            (_, i) =>
              new V(
                -4.6 + k * 1.15,
                Math.sin((i * Math.PI) / 50) * radius,
                Math.cos((i * Math.PI) / 50) * radius,
              ),
          ),
          "#bbc5ce",
          0.15,
        );
      }
      nodes.forEach((n) => {
        const end = n.position;
        const curve = new T.CubicBezierCurve3(
          origin,
          new V(-1.4, end.y * 0.045, end.z * 0.45),
          new V(1, end.y * 0.92, end.z * 0.94),
          end,
        );
        path(curve.getPoints(60), n.color, n.weight, n.key);
      });
    } else if (!land && !orbit) {
      for (let i = -5; i <= 5; i++) {
        path([new V(i, -3.5, -3.6), new V(i, -3.5, 3.6)]);
        path([new V(-5, -3.5, i * 0.72), new V(5, -3.5, i * 0.72)]);
      }
      for (const x of [-5, 5])
        for (const z of [-3.6, 3.6]) {
          path([
            new V(x, -3.5, z),
            new V(x, 3.5, z),
            new V(-x, 3.5, z),
            new V(-x, 3.5, -z),
          ]);
        }
      nodes.forEach((n) =>
        path(
          [n.position, new V(n.position.x, -3.5, n.position.z)],
          n.color,
          0.4,
        ),
      );
    }
    const spheres = nodes.map((n) => {
      const mesh = new T.Mesh(
        new T.SphereGeometry(0.13, 20, 16),
        new T.MeshStandardMaterial({ color: n.color, roughness: 0.45 }),
      );
      mesh.position.copy(n.position);
      scene.add(mesh);
      return mesh;
    });
    const sun = new T.DirectionalLight(0xffffff, 2.6);
    sun.position.set(-4, 6, 4);
    scene.add(sun, new T.AmbientLight(0xffffff, 1.1));

    const start = land ? -0.14 : fan ? -0.52 : 0.54,
      tilt = land ? 0.49 : fan ? 0.19 : orbit ? 0.62 : 0.37;
    let width = 1,
      H = 1,
      yaw = start,
      pitch = tilt,
      mx = 0,
      my = 0,
      rot = start,
      angle = tilt,
      zoom = 1,
      reset = 0;
    let selected = land ? "KSE100" : "",
      focused = false,
      hover = "",
      active = "",
      drag = false,
      downX = 0,
      downY = 0,
      oldX = 0,
      oldY = 0,
      moved = false;
    let frame = 0,
      visible = false,
      dirty = true,
      last = 0;
    const center = new V(0, land ? 1.35 : orbit ? 0.8 : 0, 0),
      target = center.clone(),
      base = center.clone();
    const hits: { key: string; x: number; y: number; w: number; h: number }[] =
      [];
    function resize() {
      width = host.clientWidth;
      H = host.clientHeight;
      const ratio = Math.min(1.65, devicePixelRatio);
      renderer?.setPixelRatio(ratio);
      renderer?.setSize(width, H, false);
      overlay.width = width * ratio;
      overlay.height = H * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      dirty = true;
    }
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    resize();
    let rise = 1;
    const world = new V();
    const project = (v: T.Vector3) => {
      world.copy(v);
      if (land) world.y *= rise;
      const p = world.project(camera);
      return { x: ((p.x + 1) * width) / 2, y: ((1 - p.y) * H) / 2, depth: p.z };
    };

    const labelOffsets = new Map<string, number>();
    let contours: T.Vector3[][] | undefined;
    function software() {
      if (height) {
        contours ??= Array.from({ length: 119 }, (_, j) =>
          Array.from({ length: 137 }, (_, k) => {
            const x = (k - 68) / 9,
              z = (j - 59) / 10;
            return new V(x, height(x, z), z);
          }),
        );
        for (const row of contours) {
          ctx.beginPath();
          for (const point of row) {
            const p = project(point);
            ctx.lineTo(p.x, p.y);
          }
          const z = row[68].z;
          const wave = 0.5 + 0.5 * Math.cos(z * 1.3 - elapsed * 2);
          ctx.strokeStyle =
            "rgba(255," +
            (181 + wave * 39) +
            "," +
            (102 + 90 * wave) +
            "," +
            (0.17 + 0.29 * wave) +
            ")";
          ctx.lineWidth = 0.85;
          ctx.stroke();
        }
      }
      lines.forEach(({ line, points }) => {
        ctx.strokeStyle = "#" + line.material.color.getHexString();
        ctx.globalAlpha = line.material.opacity;
        ctx.beginPath();
        points.forEach((v) => {
          const p = project(v);
          ctx.lineTo(p.x, p.y);
        });
        ctx.stroke();
        ctx.globalAlpha = 1;
      });
    }
    let elapsed = 0,
      orbitTime = 0,
      previous = 0,
      hold = 0,
      pulseAt = -10,
      playing = false;

    function draw(t: number) {
      frame = requestAnimationFrame(draw);
      if (!visible || document.hidden || !width || !H) {
        previous = t;
        return;
      }
      if (playing !== play.current) {
        playing = play.current;
        dirty = true;
      }
      if (
        !dirty &&
        playing &&
        !drag &&
        t - last < (renderer && !lost ? 27 : 38)
      )
        return;
      const dt = previous ? Math.min(0.25, (t - previous) * 0.001) : 0;
      previous = t;
      if (playing) {
        elapsed += dt;
        if (!drag && !hover && t > hold) orbitTime += dt;
      }
      const intro = playing ? Math.pow(Math.max(0, 1 - elapsed / 1.48), 3) : 0;
      const p = latest.current;
      if (reset !== p.view.reset) {
        reset = p.view.reset;
        orbitTime = 0;
        hold = t + 1600;
        yaw = start;
        pitch = tilt;
        mx = my = 0;
        focused = false;
        target.copy(base);
        dirty = true;
      }
      if (selected !== p.card.symbol) {
        selected = p.card.symbol;
        pulseAt = elapsed;
        const n = nodes.find((n) => n.key === selected);
        focused =
          !!n &&
          (land || orbit) &&
          (selected !== "KSE100" || hover === selected);
        if (!focused) target.copy(base);
        if (focused && n) target.copy(base).lerp(n.position, 0.61);
        dirty = true;
      }
      if (active !== (p.active ?? selected)) {
        active = p.active ?? selected;
        dirty = true;
      }
      const speed = playing ? 1 - Math.exp(-Math.max(0.016, dt) * 7) : 1;
      const drift = land
        ? 0.31 * Math.sin(orbitTime * 0.44)
        : fan
          ? 0.22 * Math.sin(orbitTime * 0.59)
          : orbit
            ? orbitTime * 0.135
            : orbitTime * 0.19;
      const pitchDrift = 0.065 * Math.sin(orbitTime * 0.53);
      const desiredYaw = yaw + drift + mx,
        desiredPitch = pitch + my + pitchDrift;

      const goal = p.view.zoom * (focused ? 1.21 : 1);
      const easing =
        Math.abs(rot - desiredYaw) +
        Math.abs(angle - desiredPitch) +
        Math.abs(goal - zoom) +
        center.distanceTo(target);
      const still = !playing && !dirty && easing < 0.0005;
      if (still) return;
      dirty = false;
      last = t;
      angle += (desiredPitch - angle) * speed;
      rot += (desiredYaw - rot) * speed;
      center.lerp(target, speed);
      zoom += (goal - zoom) * speed;
      const scale =
        Math.min(
          width / (land ? 13.6 : fan ? 11.6 : orbit ? 12.9 : 13.8),
          H / (land ? 9.7 : fan ? 9.2 : orbit ? 9.9 : 11.65),
        ) *
        zoom *
        (1 - 0.19 * intro);
      const az = rot - intro * (land ? 0.64 : 1.06),
        el = angle + intro * 0.24;
      camera.left = -(camera.right = width / (2 * scale));
      camera.top = -(camera.bottom = -H / (2 * scale));
      camera.position
        .set(
          Math.sin(az) * Math.cos(el),
          Math.sin(el),
          Math.cos(az) * Math.cos(el),
        )
        .multiplyScalar(28)
        .add(center);
      camera.lookAt(center);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      ctx.clearRect(0, 0, width, H);
      hits.length = 0;
      const key = hover || active;
      rise = land ? 1 - 0.78 * intro : 1;
      if (land)
        spheres.forEach((s, i) => (s.position.y = nodes[i].position.y * rise));
      if (surface) {
        const u = surface.uniforms,
          focus = nodes.find((n) => n.key === active) ?? nodes[0];
        u.clock.value = elapsed;
        u.rise.value = rise;
        u.source.value.copy(focus.position);
        u.accent.value.set(focus.color).convertLinearToSRGB();
        u.pulse.value = playing ? Math.max(0, 1 - (elapsed - pulseAt) / 2) : 0;
      }
      const fx = { ctx, project, elapsed, nodes, lines, key };
      stardust(ctx, width, H, elapsed, az);
      spheres.forEach((s, i) =>
        s.scale.setScalar(
          (nodes[i].key === key ? 1.4 : 1) * (land ? 0.66 : fan ? 0.78 : 1.4),
        ),
      );
      if (fan)
        lines.forEach((l) => {
          if (l.key)
            l.line.material.opacity =
              l.key === key
                ? 1
                : 0.68 * nodes.find((n) => n.key === l.key)!.weight;
        });
      if (renderer && !lost) renderer.render(scene, camera);
      else software();
      if (orbit) drawOrbits(fx);
      else if (fan) stream(fx);
      else if (!land) clusterRings(fx);
      ctx.lineWidth = 1;
      ctx.font = '500 11px "IBM Plex Mono", monospace';
      ctx.textBaseline = "middle";
      if (fan) {
        const o = project(origin);
        ctx.fillStyle = "#fff";
        ctx.fillText("Today", o.x - 16, o.y + 19);
        lines.forEach(({ key, points }) => {
          if (key)
            points
              .slice(14)
              .forEach((v) => hits.push({ ...project(v), key, w: 5, h: 5 }));
        });
      }
      const marks = nodes
        .map((n) => ({ ...n, ...project(n.position) }))
        .sort((a, b) => b.depth - a.depth);
      for (const n of marks) {
        const { x, y, color } = n,
          on = n.key === key,
          r = on ? 6 : fan ? 3 + 2 * n.weight : land ? 3.7 : 6;
        if (land) {
          const ground = project(
            new V(
              n.position.x,
              height!(n.position.x, n.position.z),
              n.position.z,
            ),
          );
          ctx.strokeStyle = color + "ad";
          ctx.beginPath();
          ctx.moveTo(x, y);
          ctx.lineTo(ground.x, ground.y);
          ctx.stroke();
        }
        const pulse = Math.sin(elapsed * 2 * (n.speed || 1));
        if (on || land || orbit) {
          const phase = loop(elapsed * (0.41 + 0.14 * n.speed) + n.position.x);
          ctx.globalAlpha = (1 - phase) * 0.78;
          ctx.strokeStyle = color;
          ctx.beginPath();
          ctx.arc(x, y, r + 2 + phase * (on ? 28 : 13), 0, 7);
          ctx.stroke();
          ctx.globalAlpha = 1;
        }
        const halo = ctx.createRadialGradient(x, y, 0, x, y, r * 3.8);
        halo.addColorStop(0, color + "a0");
        halo.addColorStop(1, color + "00");
        ctx.fillStyle = halo;
        ctx.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
        ctx.beginPath();
        ctx.arc(x, y, r, 0, 7);
        const orb = ctx.createRadialGradient(
          x - r * 0.3,
          y - r * 0.4,
          0,
          x,
          y,
          r,
        );
        orb.addColorStop(0, "#fff9e9");
        orb.addColorStop(0.41, color);
        orb.addColorStop(0.92, color + "bd");
        orb.addColorStop(1, "#fff7da");
        ctx.fillStyle = orb;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x - 1, y - 1, r * 0.45, 0, 7);
        ctx.fillStyle = "#fff9";
        ctx.fill();
        if (on || land) {
          ctx.beginPath();
          ctx.arc(x, y, r + (on ? 6 : 2.2) + pulse, 0, 7);
          ctx.strokeStyle = color + (on ? "ed" : "66");
          ctx.stroke();
        }
        hits.push({ x, y, w: 10, h: 10, key: n.key });
      }
      const priority = [
        key,
        active,
        "SYS",
        "TRG",
        "NESTLE",
        "PSO",
        "COLG",
        "MEBL",
        "DGKC",
        "UBL",
        "FFC",
        "MARI",
        "LUCK",
        "PAKT",
      ];
      const ranked = marks.slice();
      ranked.sort(
        (a, b) =>
          (priority.includes(a.key) ? priority.indexOf(a.key) : 99) -
          (priority.includes(b.key) ? priority.indexOf(b.key) : 99),
      );
      const labels: { x: number; y: number; w: number }[] = [];
      for (const n of ranked) {
        const { x, y } = n,
          on = n.key === key || n.key === active;
        if (
          !on &&
          labels.length >=
            (fan ? 1 : width < 500 ? 6 : land ? 10 : orbit ? 12 : 17)
        )
          break;
        if (x < -5 || x > width + 5 || y < 0 || y > H) continue;
        const w = ctx.measureText(n.key).width / 2 + 7;
        const slots = [
          [0, -35],
          [23, -26],
          [-22, -24],
          [0, 31],
          [35, 20],
          [-35, 20],
          [0, -51],
        ];
        const old = labelOffsets.get(n.key);
        for (const slot of [old, ...slots.keys()]) {
          if (slot === undefined) continue;
          const [dx, dy] = slots[slot];
          const a = Math.max(w + 4, Math.min(width - w - 4, x + dx)),
            b = y + dy;
          if (
            b < 12 ||
            b > H - 13 ||
            labels.some(
              (l) => Math.abs(a - l.x) < l.w + w + 5 && Math.abs(b - l.y) < 24,
            ) ||
            marks.some(
              (m) => Math.abs(a - m.x) < w + 7 && Math.abs(b - m.y) < 18,
            )
          )
            continue;
          ctx.beginPath();
          ctx.moveTo(x, y + Math.sign(dy) * 8);
          ctx.lineTo(x, b - Math.sign(dy) * 16);
          ctx.lineTo(a, b);
          ctx.strokeStyle = on ? n.color : "#c9cbd19e";
          ctx.stroke();
          ctx.fillStyle = on ? "#101113" : "#0c0d10dc";
          ctx.fillRect(a - w, b - 10, w * 2, 20);
          if (on) {
            ctx.strokeStyle = n.color;
            ctx.strokeRect(a - w, b - 10, w * 2, 20);
          }
          ctx.fillStyle = on ? n.color : "#eee";
          ctx.fillText(n.key, a - w + 7, b + 0.5);
          labelOffsets.set(n.key, slot);
          labels.push({ x: a, y: b, w });
          hits.push({ x: a, y: b, w, h: 11, key: n.key });
          break;
        }
      }
    }
    const track = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      dirty = true;
    });
    track.observe(host);
    const hit = (e: PointerEvent) => {
      const box = host.getBoundingClientRect(),
        x = e.clientX - box.left,
        y = e.clientY - box.top;
      return (
        hits
          .filter((h) => Math.abs(x - h.x) < h.w && Math.abs(y - h.y) < h.h)
          .sort(
            (a, b) =>
              Math.hypot(x - a.x, y - a.y) - Math.hypot(x - b.x, y - b.y),
          )[0]?.key ?? ""
      );
    };
    overlay.onpointerdown = (e) => {
      drag = true;
      hold = performance.now() + 2500;
      moved = false;
      oldX = downX = e.clientX;
      oldY = downY = e.clientY;
      overlay.setPointerCapture(e.pointerId);
    };
    overlay.onpointermove = (e) => {
      if (drag) {
        if (Math.hypot(e.clientX - downX, e.clientY - downY) > 4) moved = true;
        yaw -= (e.clientX - oldX) * 0.008;
        pitch = T.MathUtils.clamp(
          pitch + (e.clientY - oldY) * 0.006,
          0.09,
          1.36,
        );
        oldX = e.clientX;
        oldY = e.clientY;
      } else {
        if (play.current) {
          mx = (e.offsetX / width - 0.5) * 0.08;
          my = (e.offsetY / H - 0.5) * 0.05;
        }
        const found = hit(e);
        hold = performance.now() + 900;
        if (found !== hover) {
          hover = found;
          latest.current.hover?.(hover);
          dirty = true;
        }
        overlay.style.cursor = found ? "pointer" : "grab";
      }
    };
    overlay.onpointerleave = () => {
      mx = my = 0;
      hover = "";
      latest.current.hover?.("");
      dirty = true;
    };
    overlay.onpointercancel = () => {
      drag = false;
    };
    overlay.onpointerup = (e) => {
      drag = false;
      hold = performance.now() + 3500;
      const found = hit(e);
      if (!moved && found) {
        if (land || orbit) {
          pulseAt = elapsed;
          selected = found;
          focused = true;
          target
            .copy(base)
            .lerp(nodes.find((n) => n.key === found)!.position, 0.61);
        }
        latest.current.select(found);
        dirty = true;
      }
    };
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      track.disconnect();
      scene.traverse((o) => {
        if (o instanceof T.Mesh || o instanceof T.Line) {
          o.geometry.dispose();
          o.material.dispose();
        }
      });
      renderer?.dispose();
      renderer?.forceContextLoss();
      canvas.remove();
      overlay.remove();
    };
  }, [mode, filter, twinSymbol]);
  return (
    <div
      ref={root}
      className="scene"
      role="img"
      aria-label={
        mode === "orbit"
          ? "Five-day crash probabilities by radius"
          : mode === "terrain"
            ? "Annual returns by beta and volatility"
            : mode === "cube"
              ? "Personality clusters by beta, volatility and return"
              : "Next-day returns of the 20 closest historical sessions"
      }
    />
  );
}
