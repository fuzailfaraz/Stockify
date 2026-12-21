import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { ChevronDown, Menu, Search, CircleHelp } from "lucide-react";
import {
  cards,
  market,
  recent,
  names,
  summary,
  dateLabel,
  price,
  delta,
  tone,
  Selection,
} from "@/lib/market";
import { IconButton, Sheet } from "./Controls";

const links = [
  ["overview", "Overview"],
  ["timeline", "Timeline"],
  ["twins", "Twin Days"],
  ["personalities", "Personalities"],
  ["patterns", "Pattern Lab"],
  ["benchmarks", "Benchmarks"],
];
function Spark({ symbol }: { symbol: string }) {
  const values = (recent[symbol] ?? market).slice(-28).map((p) => p.close);
  const min = Math.min(...values),
    span = Math.max(...values) - min || 1;
  return (
    <svg className="spark" viewBox="0 0 48 20" aria-hidden>
      <polyline
        stroke="currentColor"
        strokeWidth="1.25"
        fill="none"
        points={values
          .map((v, i) =>
            [(i * 47) / 27, 18 - ((v - min) * 16) / span].join(","),
          )
          .join(" ")}
      />
    </svg>
  );
}
export default function CommandRail({ card, select }: Selection) {
  const [active, setActive] = useState("overview"),
    [popup, setPopup] = useState(""),
    [query, search] = useState("");
  const current = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const update = () =>
      setActive(
        links
          .filter(
            ([id]) =>
              (document.getElementById(id)?.getBoundingClientRect().top ??
                Infinity) <
              innerHeight * 0.36,
          )
          .at(-1)?.[0] ?? "overview",
      );
    update();
    window.addEventListener("scroll", update, { passive: true });
    const hotkey = (e: KeyboardEvent) => {
      if (
        e.key === "/" &&
        !document.querySelector("dialog[open],.big") &&
        !(e.target instanceof HTMLInputElement)
      ) {
        e.preventDefault();
        setPopup("Find symbol");
      }
    };
    window.addEventListener("keydown", hotkey);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("keydown", hotkey);
    };
  }, []);
  useEffect(() => {
    const b = current.current;
    if (b && b.offsetHeight) {
      const rail = b.parentElement!;
      if (
        b.offsetTop < rail.scrollTop ||
        b.offsetTop + b.offsetHeight > rail.scrollTop + rail.clientHeight
      )
        rail.scrollTop = b.offsetTop - rail.clientHeight / 2;
    }
  }, [card]);
  const nav = links.map(([id, name]) => (
    <a
      key={id}
      href={"#" + id}
      onClick={() => setPopup("")}
      aria-current={id === active ? "location" : undefined}
    >
      {name}
      {active === id && (
        <motion.i
          className="navLine"
          layoutId="navActive"
          transition={{ type: "spring", stiffness: 280, damping: 30 }}
        />
      )}
    </a>
  ));
  const results = cards.filter((c) =>
    (c.symbol + " " + names[c.symbol] + " " + c.sector)
      .toLowerCase()
      .includes(query.trim().toLowerCase()),
  );
  function pick(symbol: string) {
    select(symbol);
    search("");
    setPopup("");
  }
  return (
    <>
      <header>
        <a href="#overview" className="brand">
          <span />
          Stockify
        </a>
        <nav>{nav}</nav>
        <div className="status">
          <span className="dot" /> PSX{" "}
          <span className="statusLabel">Close</span>
          <time>{dateLabel(summary.meta.latest_date)}</time>
        </div>
        <div className="help">
          <IconButton
            title="About Stockify"
            action={() => setPopup("About Stockify")}
          >
            <CircleHelp />
          </IconButton>
        </div>
        <button
          className="mobileSelector"
          onClick={() => setPopup("Find symbol")}
        >
          {card.symbol}
          <ChevronDown size={15} />
        </button>
        <div className="menu">
          <IconButton title="Navigation" action={() => setPopup("Navigation")}>
            <Menu />
          </IconButton>
        </div>
      </header>
      <aside>
        <div className="railTitle">
          <h3>Market tape</h3>
          <span className="count">{cards.length}</span>
          <IconButton
            title="Find symbol (/)"
            action={() => setPopup("Find symbol")}
          >
            <Search />
          </IconButton>
        </div>
        <div className="railRow micro">
          <span>Symbol</span>
          <span />
          <span>Last</span>
          <span>Chg %</span>
        </div>
        <div className="tape">
          {cards.map((c) => (
            <button
              key={c.symbol}
              ref={c === card ? current : null}
              onClick={() => pick(c.symbol)}
              aria-pressed={c === card}
              className={"railRow " + tone(c.ret_pct)}
            >
              {c === card && <motion.i layoutId="active-rail" />}
              <strong>{c.symbol}</strong>
              <Spark symbol={c.symbol} />
              <span>{price(c.close)}</span>
              <span>{delta(c.ret_pct)}</span>
            </button>
          ))}
        </div>
        <div className="railFoot">
          {summary.meta.stocks_count} stocks <span>/</span>{" "}
          {summary.meta.sectors_count} sectors
        </div>
      </aside>
      {popup && (
        <Sheet
          title={popup}
          close={() => {
            setPopup("");
            search("");
          }}
        >
          {popup === "Navigation" ? (
            <div className="mobileNav">
              {nav}
              <button onClick={() => setPopup("About Stockify")}>
                About Stockify
              </button>
            </div>
          ) : popup === "About Stockify" ? (
            <>
              <p>
                Stockify explores the Pakistan Stock Exchange across{" "}
                {price(market.length, 0)} trading sessions. Prices and signals
                reflect the {dateLabel(card.date)} close in the dataset. The
                tape shows daily changes and 28-session price traces.
              </p>
              <p>
                Press / to find a symbol. Drag a 3D view to rotate it, or use
                the symbol rail. Select a date on the timeline to inspect the
                market session.
              </p>
              <p>Historical model estimates are uncertain. {card.disclaimer}</p>
              <a
                className="link"
                href="https://github.com/fuzailfaraz/Stockify"
                target="_blank"
                rel="noreferrer"
              >
                Stockify source & methodology ↗
              </a>
            </>
          ) : (
            <>
              <input
                type="search"
                autoFocus
                aria-label="Ticker, sector or name"
                value={query}
                onChange={(e) => search(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && results.length)
                    pick(results[0].symbol);
                }}
                placeholder="Ticker, sector or company name"
              />
              {!results.length && <p>No matching symbols.</p>}
              {results.map((c) => (
                <button
                  key={c.symbol}
                  className="result"
                  onClick={() => pick(c.symbol)}
                >
                  <strong>{c.symbol}</strong>
                  {names[c.symbol]}
                  <span className={tone(c.ret_pct)}>{delta(c.ret_pct)}</span>
                </button>
              ))}
            </>
          )}
        </Sheet>
      )}
    </>
  );
}
