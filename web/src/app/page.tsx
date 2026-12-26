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
import Predictions, { DmTag } from "@/components/Predictions";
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
        <DmTag steps="Data preprocessing, feature engineering and a summary of the mined results." />
        <HeroTickerAndReportCard
          card={card}
          select={select}
          lang={lang}
          setLang={setLang}
        />
        <DmTag steps="Exploratory analysis of time series data." />
        <MarketTimelineChart card={card} />
        <DmTag steps="K-Nearest Neighbours (similar days) and K-Means clustering (stock types)." />
        <TwinDaysAndPersonalities card={card} select={select} />
        <DmTag steps="Association rules (Apriori), rare rules (multiple minimum support) and sequence mining." />
        <PatternLabSection key={selectedSymbol} card={card} lang={lang} />
        <DmTag steps="Decision tree, Bagging, AdaBoost, forecasting, anomaly detection and model evaluation." />
        <ModelBenchmarksSection card={card} lang={lang} />
        <DmTag steps="Classification (Logistic Regression, Random Forest) with a time-ordered train, validation and test split." />
        <Predictions symbol={selectedSymbol} />
        <footer>
          Stockify · {t.pricesAsOf} {summary.meta.latest_date}
          <span>{t.disclaimer}</span>
        </footer>
      </main>
    </Player>
  );
}
