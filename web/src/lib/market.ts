import summary from "@/data/summary.json";
import mining from "@/data/mining.json";
import series from "@/data/series.json";
import type {
  MarketPoint,
  StockPoint,
  ReportCard,
  StockPersonality,
  TwinDay,
} from "./types";

export { summary, mining };
export const cards = summary.report_cards as ReportCard[];
export const stocks = summary.personalities as StockPersonality[];
export const market = series.KSE100 as MarketPoint[];
export const recent = series.stocks as Record<string, StockPoint[]>;
export const twins = (s: string) =>
  (mining.m7_twin_days_by_symbol as Record<string, TwinDay[]>)[s] ??
  mining.m7_twin_days;
export const price = (n: number, d = 2) =>
  n.toLocaleString("en-US", {
    minimumFractionDigits: d,
    maximumFractionDigits: d,
  });
export const pct = (n: number, d = 1) => (n * 100).toFixed(d) + "%";
export const delta = (n: number) => (n > 0 ? "+" : "") + n.toFixed(2) + "%";
export const tone = (n: number) => (n > 0 ? "pos" : n < 0 ? "neg" : "");
export const dateLabel = (s: string) =>
  new Date(s + "T00:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
import type { Lang } from "./i18n";

export type Selection = {
  card: ReportCard;
  select: (s: string) => void;
  lang?: Lang;
  setLang?: (l: Lang) => void;
};
const returns = market.flatMap((p) => (p.ret === null ? [] : [p.ret / 100]));
const mean = returns.reduce((a, b) => a + b, 0) / returns.length;
const index = {
  symbol: "KSE100",
  beta_kse100: 1,
  avg_ret_ann: mean * 252,
  volatility_ann: Math.sqrt(
    (252 * returns.reduce((a, b) => a + (b - mean) ** 2, 0)) /
      (returns.length - 1),
  ),
};
export const terrain = [index, ...stocks].map((p) => ({
  ...p,
  card: cards.find((c) => c.symbol === p.symbol)!,
}));
export const riskColors = {
  GREEN: "#22cb93",
  YELLOW: "#ffb13d",
  RED: "#ff5048",
};
export const names: Record<string, string> = {
  KSE100: "KSE-100 Index",
  COLG: "Colgate-Palmolive Pakistan",
  DGKC: "D.G. Khan Cement",
  EFERT: "Engro Fertilizers",
  ENGROH: "Engro Holdings",
  FFC: "Fauji Fertilizer",
  HBL: "Habib Bank",
  HUBC: "Hub Power Company",
  LUCK: "Lucky Cement",
  MARI: "Mari Energies",
  MCB: "MCB Bank",
  MEBL: "Meezan Bank",
  MLCF: "Maple Leaf Cement",
  NESTLE: "Nestlé Pakistan",
  OGDC: "Oil & Gas Development",
  PAKT: "Pakistan Tobacco",
  PPL: "Pakistan Petroleum",
  PSO: "Pakistan State Oil",
  SYS: "Systems Limited",
  TRG: "TRG Pakistan",
  UBL: "United Bank",
};
