"use client";

import { useState } from "react";
import { Player } from "@/components/Playback";
import { cards, summary } from "@/lib/market";
import HeroTickerAndReportCard from "@/components/HeroTickerAndReportCard";
import MarketTimelineChart from "@/components/MarketTimelineChart";
import TwinDaysAndPersonalities from "@/components/TwinDaysAndPersonalities";
import PatternLabSection from "@/components/PatternLabSection";
import ModelBenchmarksSection from "@/components/ModelBenchmarksSection";
import CommandRail from "@/components/CommandRail";

export default function HomePage() {
  const [selectedSymbol, select] = useState("KSE100");
  const card = cards.find((c) => c.symbol === selectedSymbol)!;
  return (
    <Player>
      <CommandRail card={card} select={select} />
      <main>
        <HeroTickerAndReportCard card={card} select={select} />
        <MarketTimelineChart card={card} />
        <TwinDaysAndPersonalities card={card} select={select} />
        <PatternLabSection key={selectedSymbol} card={card} />
        <ModelBenchmarksSection card={card} />
        <footer>
          Stockify · PSX close {summary.meta.latest_date}
          <span>{card.disclaimer}</span>
        </footer>
      </main>
    </Player>
  );
}
