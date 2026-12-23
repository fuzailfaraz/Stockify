"use client";

import { useState } from "react";
import { Player } from "@/components/Playback";
import { cards, summary } from "@/lib/market";
import { UI_TEXT, type Lang } from "@/lib/i18n";
import HeroTickerAndReportCard from "@/components/HeroTickerAndReportCard";
import MarketTimelineChart from "@/components/MarketTimelineChart";
import TwinDaysAndPersonalities from "@/components/TwinDaysAndPersonalities";
import PatternLabSection from "@/components/PatternLabSection";
import ModelBenchmarksSection from "@/components/ModelBenchmarksSection";
import CommandRail from "@/components/CommandRail";

export default function HomePage() {
  const [selectedSymbol, select] = useState("KSE100");
  const [lang, setLang] = useState<Lang>("EN");
  const card = cards.find((c) => c.symbol === selectedSymbol)!;
  const t = UI_TEXT[lang];
  return (
    <Player>
      <CommandRail card={card} select={select} lang={lang} setLang={setLang} />
      <main>
        <HeroTickerAndReportCard
          card={card}
          select={select}
          lang={lang}
          setLang={setLang}
        />
        <MarketTimelineChart card={card} />
        <TwinDaysAndPersonalities card={card} select={select} />
        <PatternLabSection key={selectedSymbol} card={card} lang={lang} />
        <ModelBenchmarksSection card={card} lang={lang} />
        <footer>
          Stockify · {t.pricesAsOf} {summary.meta.latest_date}
          <span>{t.disclaimer}</span>
        </footer>
      </main>
    </Player>
  );
}
