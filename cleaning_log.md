# Cleaning Log (`cleaning_log.md`)

## 1. Combined Raw Data
- Rows: **48,374**, Symbols: **21**

## 2. Master Trading Calendar (KSE-100)
- Total PSX trading days: **2221** (2018-01-01 to 2026-12-18)
- Dropped Yahoo non-trading weekday/holiday placeholder rows outside master calendar.

## 3. Missing Values & No-Trade Days (Lab 1)
- Unresolved missing closes after 1-2 day forward-fill: **0** (0.000%, target < 1%).
- Zero-volume / suspended days flagged with `no_trade = 1` (not dropped, except unresolved gaps in `ENGROH` merger window).

## 4. Corporate Actions & Data Feed Corrections
- MARI: Divided 1649 pre-2024-09-05 rows by 9.0 (800% bonus/9:1 split alignment).
- LUCK: Scaled all pre-2025-02-26 rows uniformly by 1/5 and replaced Feb-Apr 2025 Yahoo split-glitch window with split-adjusted PSX OHLCV (5:1 split on 2025-04-28).
- SYS: Scaled all pre-2025-04-09 rows uniformly by 1/5 and replaced Apr-Jun 2025 Yahoo split-glitch window with split-adjusted PSX OHLCV (5:1 split on 2025-06-02).
- UBL: Scaled all pre-2025-04-28 rows uniformly by 1/2 and replaced Apr-Jun 2025 Yahoo split-glitch window with split-adjusted PSX OHLCV (2:1 split on 2025-06-23).
- HUBC: Adjusted pre-2022-10-11 adj_close by 0.80387 for Rs 15.50/sh ex-dividend.
- ENGROH: Adjusted pre-2023-05-05 adj_close by 0.87155 for Rs 15.00/sh ex-dividend.
- Synced 415 active PSX trading volumes where Yahoo reported volume=0 on local holiday overlaps.

## 5. Outlier & Return Audit (Lab 12 IQR)
- Moves > 10.5% remaining after corporate-action fixes: **6** (all verified real PSX moves such as COVID-19 halts, July 2023 IMF surge, Jan 2025 ENGROH merger volatility).
- Total 1.5x IQR return outliers across all symbols: **4256**; 5.0x IQR extreme outliers: **414** (preserved as real market events).
