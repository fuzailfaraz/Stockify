"use client";
import CandleStage from "./CandleStage";
import dynamic from "next/dynamic";
import { useState } from "react";
import { Info, Minus, Plus, RotateCcw, Orbit, Mountain } from "lucide-react";
import { cards, market, pct, Selection, terrain, twins } from "@/lib/market";
import { PlaybackButton } from "./Playback";
import { Expandable, IconButton, Sheet } from "./Controls";
import type { SceneProps } from "./SpatialScene";
const Scene = dynamic(() => import("./SpatialScene"), {
  ssr: false,
  loading: () => <span className="loading">Plotting data…</span>,
});

function Plot(props: Omit<SceneProps, "view">) {
  const [view, change] = useState({ zoom: 1, reset: 0 });
  return (
    <div className="plot">
      <Scene {...props} view={view} />
      <div className="plotFoot">
        <span>
          <Orbit size={15} />
          Drag to rotate
        </span>
        <div className="tools">
          <PlaybackButton />
          <IconButton
            title="Zoom out"
            action={() =>
              change({ ...view, zoom: Math.max(0.65, view.zoom - 0.15) })
            }
          >
            <Minus />
          </IconButton>
          <IconButton
            title="Zoom in"
            action={() =>
              change({ ...view, zoom: Math.min(2.2, view.zoom + 0.15) })
            }
          >
            <Plus />
          </IconButton>
          <IconButton
            title="Reset view"
            action={() => change({ zoom: 1, reset: view.reset + 1 })}
          >
            <RotateCcw />
          </IconButton>
        </div>
      </div>
    </div>
  );
}
export function MarketTerrain3D(props: Selection) {
  const [mode, setMode] = useState("Candles");
  const orbit = mode === "Risk orbit",
    candles = mode === "Candles";
  const [info, show] = useState(false),
    [hover, setHover] = useState("");
  const focus = terrain.find((t) => t.symbol === hover);
  return (
    <Expandable className="landscape">
      <div className="plotTitle">
        <div className="flex items-center gap-2">
          <h2 key={String(orbit)}>
            {candles ? "Price replay" : orbit ? "Risk orbit" : "Market terrain"}
          </h2>
          <IconButton title="Reading the terrain" action={() => show(true)}>
            <Info />
          </IconButton>
        </div>
        {!candles && (
          <div className="legend">
            {["GREEN", "YELLOW", "RED"].map((v, i) => (
              <span key={v}>
                <i className={"dot " + v} />
                {["Low risk", "Caution", "High risk"][i]}{" "}
                <b>{cards.filter((c) => c.color === v).length}</b>
              </span>
            ))}
          </div>
        )}
      </div>
      <div className="sceneTabs">
        {["Candles", "Terrain", "Risk orbit"].map((v) => (
          <button
            key={v}
            aria-pressed={v === mode}
            onClick={() => {
              setHover("");
              setMode(v);
            }}
          >
            {v}
          </button>
        ))}
      </div>
      {candles ? (
        <CandleStage key={props.card.symbol} symbol={props.card.symbol} />
      ) : (
        <Plot
          key={String(orbit)}
          mode={orbit ? "orbit" : "terrain"}
          {...props}
          hover={setHover}
        />
      )}
      {focus && (
        <div className="hoverInfo">
          {focus.symbol}　
          {orbit ? "5D " + pct(focus.card.crash_prob_5d) + "　" : ""}β{" "}
          {focus.beta_kse100.toFixed(2)}　Vol {pct(focus.volatility_ann)}
          　Return {pct(focus.avg_ret_ann)}
        </div>
      )}
      {info && (
        <Sheet title="Reading the 3D views" close={() => show(false)}>
          <p>
            The replay loops through historical sessions. Each candle shows
            adjusted open and close, with wicks marking the high and low. The
            columns below show volume. Hover to inspect or drag to rotate. The
            report stays on the latest close.
          </p>
          <p>
            In Risk Orbit, KSE100 is the center. Companies with higher five-day
            crash probabilities sit on wider orbits. Height shows annual return
            and stocks are ordered by beta. The camera moves around a fixed
            snapshot.
          </p>
          <p>
            Each beacon represents one PSX symbol. From the initial view, beta
            increases to the right and annual volatility increases toward the
            back. Higher beacons indicate higher annualized mean return.
          </p>
          <p>
            The mesh interpolates the return landscape beneath the beacons. Risk
            colors come from the report cards. Faster pulses indicate a higher
            five-session crash probability.
          </p>
          <p>
            KSE100 has a beta of 1 by definition. Its return and volatility use{" "}
            {market.length.toLocaleString("en-US")} index sessions, annualized
            over 252 trading days.
          </p>
          <p>
            Hover to inspect the coordinates. Select any beacon to focus the
            view and update the report.
          </p>
        </Sheet>
      )}
    </Expandable>
  );
}
export function TwinDays3D({
  card,
  active,
  choose,
}: {
  card: Selection["card"];
  active: number;
  choose: (i: number) => void;
}) {
  const days = twins(card.symbol);
  function pick(s: string) {
    const i = days.findIndex((d) => d.date === s);
    if (i >= 0) choose(i);
  }
  return (
    <Plot
      mode="twins"
      card={card}
      active={days[active].date}
      select={pick}
      hover={pick}
    />
  );
}
export function PersonalityCube3D({
  filter,
  ...props
}: Selection & { filter: string }) {
  return <Plot {...props} mode="cube" filter={filter} />;
}
