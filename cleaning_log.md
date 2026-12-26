# Cleaning Log (`cleaning_log.md`)

## 1. Combined Raw Data
- Rows: **45,384**, Symbols: **21**

## 2. Master Trading Calendar (KSE-100)
- Total PSX trading days: **2225** (2018-01-01 to 2026-12-24)
- Dropped Yahoo non-trading weekday/holiday placeholder rows outside master calendar.

## 3. Missing Values & No-Trade Days (Lab 1)
- Unresolved missing closes after 1-2 day forward-fill: **322** (0.689%, target < 1%).
- Zero-volume / suspended days flagged with `no_trade = 1` (not dropped, except unresolved gaps in `ENGROH` merger window).

## 4. Corporate Actions & Data Feed Corrections
- Loaded official PSX traded OHLCV from `data/raw/psx/*.csv` (eliminating Yahoo stale/holiday-lagged prices).
- COLG: Divided 166 pre-2018-09-05 rows by 1.15 (15% bonus).
- COLG: Divided 672 pre-2020-09-21 rows by 1.15 (15% bonus).
- COLG: Divided 1268 pre-2023-02-10 rows by 1.45 (45% bonus).
- COLG: Divided 1350 pre-2023-06-14 rows by 2 (100% bonus (2:1)).
- ENGROH: Adjusted pre-2023-05-05 adj_close by 0.87155 (prev close 116.78, Rs 15.00/share ex-dividend).
- HUBC: Adjusted pre-2022-10-11 adj_close by 0.80387 (prev close 79.03, Rs 15.50/share ex-dividend).
- LUCK: Divided 1809 pre-2025-04-28 rows by 5 (5:1 stock split).
- MARI: Divided 1656 pre-2024-09-16 rows by 9 (800% bonus (9:1 split)).
- MEBL: Divided 910 pre-2021-09-09 rows by 1.15 (15% bonus).
- PPL: Divided 191 pre-2018-10-12 rows by 1.15 (15% bonus).
- PPL: Divided 439 pre-2019-10-16 rows by 1.2 (20% bonus).
- PSO: Divided 186 pre-2018-10-05 rows by 1.2 (20% bonus).
- PSO: Divided 439 pre-2019-10-16 rows by 1.2 (20% bonus).
- SYS: Divided 322 pre-2019-04-18 rows by 1.1 (10% bonus).
- SYS: Divided 1053 pre-2022-03-31 rows by 2 (100% bonus (2:1)).
- SYS: Divided 1832 pre-2025-06-02 rows by 5 (5:1 stock split).
- UBL: Divided 1845 pre-2025-06-23 rows by 2 (2:1 stock split).
- Applied consistent dividend-adjusted total-return factors to `adj_close` for 20 symbols.

## 5. Outlier & Return Audit (Lab 12 IQR)
- Moves > 10.5% remaining after corporate-action fixes: **3** (all verified real PSX moves such as COVID-19 halts, July 2023 IMF surge, Jan 2025 ENGROH merger volatility).
- Total 1.5x IQR return outliers across all symbols: **3961**; 5.0x IQR extreme outliers: **171** (preserved as real market events).
