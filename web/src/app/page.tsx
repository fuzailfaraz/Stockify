"use client";

import { useState } from "react";
import summaryData from "@/data/summary.json";
import miningData from "@/data/mining.json";
import seriesData from "@/data/series.json";
import type {
  AssocRule,
  EventImpactRow,
  MarketPoint,
  MisRule,
  ModelComparisonRow,
  ReportCard,
  StockPersonality,
  StockPoint,
  TrustScore,
  TwinDay,
} from "@/lib/types";
import HeroTickerAndReportCard from "@/components/HeroTickerAndReportCard";
import MarketTimelineChart from "@/components/MarketTimelineChart";
import TwinDaysAndPersonalities from "@/components/TwinDaysAndPersonalities";
import PatternLabSection from "@/components/PatternLabSection";
import ModelBenchmarksSection from "@/components/ModelBenchmarksSection";

export default function HomePage() {
  const [selectedSymbol, setSelectedSymbol] = useState<string>("KSE100");
  const [romanUrdu, setRomanUrdu] = useState<boolean>(true);

  const cards = summaryData.report_cards as ReportCard[];
  const trustScores = summaryData.trust_scores as TrustScore[];
  const personalities = summaryData.personalities as StockPersonality[];
  const eventImpact = summaryData.event_impact as EventImpactRow[];

  const kseSeries = seriesData.KSE100 as MarketPoint[];
  const stockSeries = seriesData.stocks as Record<string, StockPoint[]>;

  return (
    <main className="min-h-screen bg-observatory-grid">
      <HeroTickerAndReportCard
        cards={cards}
        selectedSymbol={selectedSymbol}
        onSelectSymbol={setSelectedSymbol}
        romanUrdu={romanUrdu}
        onToggleRomanUrdu={() => setRomanUrdu((v) => !v)}
        trustScores={trustScores}
        latestDate={summaryData.meta.latest_date}
        stockForecasts={miningData.m6_stock_forecasts}
      />

      <MarketTimelineChart
        selectedSymbol={selectedSymbol}
        kseSeries={kseSeries}
        stockSeries={stockSeries}
        eventImpact={eventImpact}
      />

      <TwinDaysAndPersonalities
        selectedSymbol={selectedSymbol}
        twinDaysBySymbol={miningData.m7_twin_days_by_symbol as Record<string, TwinDay[]>}
        fallbackTwinDays={miningData.m7_twin_days as TwinDay[]}
        knnKSelection={miningData.m7_knn_k}
        personalities={personalities}
        onSelectSymbol={(sym) => {
          setSelectedSymbol(sym);
          document.getElementById("report-card")?.scrollIntoView({ behavior: "smooth" });
        }}
      />

      <PatternLabSection
        selectedSymbol={selectedSymbol}
        comovement={miningData.m2_comovement as AssocRule[]}
        predictive={miningData.m2_predictive as AssocRule[]}
        misRules={miningData.m3_mis_rules as MisRule[]}
        transition={miningData.m4_transition}
        funnel={miningData.m4_funnel}
        threeGrams={miningData.m4_3grams}
      />

      <ModelBenchmarksSection
        modelComparison={miningData.m5_comparison as ModelComparisonRow[]}
        forecast={miningData.m6_forecast}
        anomalyEval={miningData.m6_anomaly_eval}
        trustScores={trustScores}
      />
    </main>
  );
}
