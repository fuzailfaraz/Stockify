export interface ReportCard {
  symbol: string;
  sector: string;
  personality: string;
  date: string;
  close: number;
  ret_pct: number;
  color: "GREEN" | "YELLOW" | "RED";
  color_label: string;
  mood_today: "Calm" | "Nervous" | "Panic";
  direction_call: string;
  direction_prob_up: number;
  trust_tier: "High" | "Medium" | "Low";
  trust_cases: number;
  trust_hit_rate?: number;
  trust_baseline?: number;
  why: string;
  twin_days_summary: string;
  abnormal_today: string;
  crash_watch_5d: string;
  crash_prob_5d: number;
  sector_breadth: string;
  roman_urdu: string;
  disclaimer: string;
}

export interface TrustScore {
  signal: string;
  tier: "High" | "Medium" | "Low";
  hit_rate: number;
  baseline_rate: number;
  edge: number;
  n_cases: number;
}

export interface StockPersonality {
  symbol: string;
  sector: string;
  avg_ret_ann: number;
  volatility_ann: number;
  max_drawdown: number;
  beta_kse100: number;
  avg_volume_log: number;
  share_big_drop: number;
  cluster_id: number;
  personality: "Steady" | "Balanced" | "Aggressive" | "Wild";
}

export interface SectorStat {
  sector: string;
  n_rows: number;
  median_ret_pct: number;
  mean_ret_pct: number;
  volatility_pct: number;
  big_move_pct: number;
  median_vol: number;
}

export interface LatestSectorRow {
  date: string;
  sector_code: string;
  sector_name: string;
  n_stocks: number;
  n_adv: number;
  n_dec: number;
  n_unch: number;
  sector_ret: number;
  turnover_proxy: number;
  breadth: number | null;
  sector_event: string;
}

export interface EventImpactRow {
  event: string;
  days: number;
  avg_abs_move_pct: number;
  baseline_abs_move_pct: number;
  big_drop_rate_pct: number;
  baseline_big_drop_pct: number;
}

export interface MarketPoint {
  date: string;
  close: number;
  ret: number | null;
  vol20: number | null;
  sma10: number | null;
  ema10: number | null;
  regime: string;
  event: string;
  abn15: number;
  abn50: number;
  budget: number;
  sbp: number;
  imf: number;
}

export interface StockPoint {
  date: string;
  close: number;
  ret: number | null;
  sma10: number | null;
  volume: number;
  regime: string;
  event: string;
}

export interface TwinDay {
  date: string;
  ret: number;
  vol5: number;
  regime: string;
  next_ret: number;
  up_next: number;
  distance: number;
}

export interface AssocRule {
  antecedents_str: string;
  consequents_str: string;
  support: number;
  confidence: number;
  lift: number;
  test_support: number;
  test_confidence: number;
  test_lift: number;
  test_cases: number;
}

export interface MisRule {
  antecedent: string;
  consequent: string;
  k: number;
  min_mis: number;
  support: number;
  confidence: number;
  lift: number;
  train_cases: number;
  lab7_strict_70: boolean;
  test_support: number;
  test_confidence: number;
  test_lift: number;
  test_cases: number;
}

export interface ModelComparisonRow {
  target: string;
  model: string;
  cv_train_macro_f1: number;
  val_macro_f1: number;
  val_acc: number;
  val_baseline?: number;
  val_n_days?: number;
  val_ci_low?: number;
  val_ci_high?: number;
  test_macro_f1: number;
  test_acc: number;
  test_baseline?: number;
  test_n_days?: number;
  test_ci_low?: number;
  test_ci_high?: number;
  test_prec_1: number;
  test_recall_1: number;
  test_tp: number;
  test_fp: number;
  test_fn: number;
  test_tn: number;
  test_cost: number;
}

export interface WalkForwardRow {
  target: string;
  test_year: number;
  train_days: number;
  n_days: number;
  accuracy: number;
  baseline: number;
  ci_low: number;
  ci_high: number;
  macro_f1: number;
}

export interface CalibrationRow {
  target: string;
  prob_bin: string;
  n_days: number;
  mean_pred_prob: number;
  observed_rate: number;
  brier_score: number;
}

export interface LiveTrackRow {
  total_logged: number;
  scored_rows: number;
  scored_with_signal: number;
  accuracy: number | null;
  baseline: number | null;
  ci_low: number | null;
  ci_high: number | null;
}

export interface StockCorrMatrix {
  symbols: string[];
  matrix: number[][];
}
