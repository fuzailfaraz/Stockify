export type Lang = "EN" | "UR";

export const UI_TEXT: Record<
  Lang,
  {
    reportCard: string;
    nextDayDir: string;
    crashWatch5d: string;
    marketMood: string;
    sectorBreadth: string;
    modelTrust: string;
    signalBreakdown: string;
    noClearSignal: string;
    noReliableEstimate: string;
    directionUp: string;
    directionDown: string;
    marketTimeline: string;
    twinDaysTitle: string;
    personalitiesTitle: string;
    patternLab: string;
    crashWarnings: string;
    coMovement: string;
    nextDay: string;
    sequences: string;
    modelBenchmarks: string;
    directionTab: string;
    crashTab: string;
    walkForwardTitle: string;
    calibrationTitle: string;
    diversificationTitle: string;
    liveTrackRecordTitle: string;
    aboutStockify: string;
    pricesAsOf: string;
    hitLabel: string;
    disclaimer: string;
    moods: Record<string, string>;
    risks: Record<string, string>;
    tiers: Record<string, string>;
  }
> = {
  EN: {
    reportCard: "Report card",
    nextDayDir: "Next-day direction",
    crashWatch5d: "5-day crash watch",
    marketMood: "Market mood",
    sectorBreadth: "Sector breadth",
    modelTrust: "Model trust",
    signalBreakdown: "Signal breakdown",
    noClearSignal: "No clear signal",
    noReliableEstimate: "No reliable estimate",
    directionUp: "↑ Up",
    directionDown: "↓ Down",
    marketTimeline: "Market timeline",
    twinDaysTitle: "Historical twin days",
    personalitiesTitle: "Stock personalities",
    patternLab: "Pattern Lab",
    crashWarnings: "Crash warnings",
    coMovement: "Co-movement",
    nextDay: "Next day",
    sequences: "Sequences",
    modelBenchmarks: "Model benchmarks",
    directionTab: "Direction",
    crashTab: "5-day crash",
    walkForwardTitle: "Walk-forward yearly check (expanding window)",
    calibrationTitle: "Probability calibration (predicted vs observed)",
    diversificationTitle: "252-day return correlation checker",
    liveTrackRecordTitle: "Live append-only prediction log",
    aboutStockify: "About Stockify",
    pricesAsOf: "PSX close",
    hitLabel: "hit",
    disclaimer: "Educational only, not financial advice.",
    moods: { Calm: "Calm", Nervous: "Nervous", Panic: "Panic" },
    risks: {
      "High Risk": "High Risk",
      Caution: "Caution",
      "Calm / Positive": "Calm / Positive",
    },
    tiers: { High: "High", Medium: "Medium", Low: "Low" },
  },
  UR: {
    reportCard: "Report card",
    nextDayDir: "Agle din ka rukh",
    crashWatch5d: "5-din bari girawat ka khatra",
    marketMood: "Market ka mahaul",
    sectorBreadth: "Sectors ka haal",
    modelTrust: "Model par bharosa",
    signalBreakdown: "Signal ki tafseel",
    noClearSignal: "Koi wazeh ishara nahi",
    noReliableEstimate: "Koi bharosemand andaza nahi",
    directionUp: "↑ Oopar",
    directionDown: "↓ Neeche",
    marketTimeline: "Market ki tareekh",
    twinDaysTitle: "Miltay jultay puranay din",
    personalitiesTitle: "Stocks ka mizaj",
    patternLab: "Pattern Lab",
    crashWarnings: "Girawat ke isharay",
    coMovement: "Saath chalne walay",
    nextDay: "Agla din",
    sequences: "Lagatar silsilay",
    modelBenchmarks: "Models ki karkardagi",
    directionTab: "Rukh (Oopar/Neeche)",
    crashTab: "5-din girawat",
    walkForwardTitle: "Saal-ba-saal walk-forward jaanch",
    calibrationTitle: "Andazon ki durustgi (Calibration)",
    diversificationTitle: "252-din diversification jaanch",
    liveTrackRecordTitle: "Rozana prediction log",
    aboutStockify: "Stockify ke baray mein",
    pricesAsOf: "PSX band",
    hitLabel: "durust",
    disclaimer: "Sirf taleem ke liye hai, mali mashwara nahi.",
    moods: { Calm: "Pur-sukoon", Nervous: "Bechain", Panic: "Ghabrahat" },
    risks: {
      "High Risk": "Zyada Khatra",
      Caution: "Ehtiyat",
      "Calm / Positive": "Behtar / Pur-sukoon",
    },
    tiers: { High: "Zyada", Medium: "Darmiyana", Low: "Kam" },
  },
};

export function formatRuleToken(text: string): string {
  return text
    .replace(/\b[YT]_/g, "")
    .replace(/SecBanks/g, "Banks")
    .replace(/SecOilExp/g, "Oil & Gas Exploration")
    .replace(/SecOilMkt/g, "Oil & Gas Marketing")
    .replace(/SecCement/g, "Cement")
    .replace(/SecFert/g, "Fertilizer")
    .replace(/SecPower/g, "Power")
    .replace(/SecTech/g, "Tech")
    .replace(/Sec([A-Z])/g, "$1")
    .replace(/Regime_Calm/g, "Calm mood")
    .replace(/Regime_Nervous/g, "Nervous mood")
    .replace(/Regime_Panic/g, "Panic mood")
    .replace(/Event_BudgetWeek/g, "Budget week")
    .replace(/Event_SbpDay/g, "SBP policy day")
    .replace(/Event_ImfOrShock/g, "IMF / shock")
    .replace(/Event_Ramadan/g, "Ramadan")
    .replace(/T_Next5d_BigDrop/g, "Sharp drop in next 5d")
    .replaceAll("BigDrop", "sharp drop")
    .replaceAll("BigRise", "sharp rise")
    .replaceAll("Drop", "drop")
    .replaceAll("Rise", "rise")
    .replaceAll("_", " ");
}
