# Data Sources Log (`data_sources.md`)

**Download Date:** 2026-12-20  
**Coverage:** `2018-01-01` to `2026-12-18` (2,221 PSX KSE-100 trading days)  
**Primary Sources:**
1. **PSX Data Portal (`dps.psx.com.pk` via `psxdata` v1.2.0):**
   - Official end-of-day (EOD) OHLCV for all 20 selected stocks and the **KSE-100** index (`KSE100`), plus KSE-100 constituent weights (`kse100_constituents.csv`), 38-sector daily snapshot (`sector_snapshot.csv`), and full 1,086-symbol sector mapping (`symbol_sector_map.csv`).
2. **Yahoo Finance (`query1.finance.yahoo.com/v8/finance/chart`):**
   - Daily OHLCV + **`adj_close`** (adjusted for cash dividends, bonus shares, and splits) for 18 of the 20 `.KA` stocks, plus macro series **USD/PKR** (`PKR=X`) and **Brent Crude** (`BZ=F`).
3. **FinSight-PK Open Archive (Cross-check & SBP reference):**
   - Used to cross-check `KSE100` historical index closes (`KSE100_finsight_ref.csv`) and pull historical SBP policy rate changes (`EXT_SBP_POLICY_RATE.csv`).

## Stock Universe (20 Stocks + KSE-100 Index)
| Sector | Tickers | Notes / Replacements |
|---|---|---|
| Oil & Gas | `OGDC`, `PPL`, `PSO`, `MARI` | Full 2018–2026 history on both Yahoo and PSX |
| Banks | `HBL`, `UBL`, `MCB`, `MEBL` | Full 2018–2026 history on both Yahoo and PSX |
| Cement | `LUCK`, `DGKC`, `MLCF` | Full 2018–2026 history on both Yahoo and PSX |
| Fertilizer | `FFC`, `EFERT`, `ENGROH` | `ENGRO` restructured into `ENGROH` (Jan 2025) and returned 404 on Yahoo; replaced with `ENGROH` from official PSX Data Portal (2,201 trading days, 2018–2026) |
| Power | `HUBC` | Unavailable (404) on Yahoo Finance; sourced directly from official PSX Data Portal (2,221 trading days, 2018–2026) |
| Tech | `SYS`, `TRG` | Full 2018–2026 history on both Yahoo and PSX |
| Others | `NESTLE`, `PAKT`, `COLG` | Filled to 20 stocks as specified in PRD Section 6 |
| Index | `KSE100` | `^KSE` was delisted on Yahoo Finance; sourced directly from official PSX Data Portal (`psxdata.stocks('KSE100')`, 2,221 trading days) |

## Cross-Check Summary (`cross_check_yahoo_vs_psx.csv`)
- **Total checked pairs:** 57 random overlapping dates (3 per stock across 18 dual-source stocks + 3 dates for `KSE100` vs FinSight-PK reference).
- **Exact/within 0.5% matches:** **52 / 57**.
- **5 expected differences (>0.5%):** All 5 occur in 2019–2020 on `MEBL` (2 dates), `SYS` (1 date), and `COLG` (2 dates) where Yahoo's `close` is retroactively adjusted for PSX bonus share issues whereas PSX reports unadjusted historical trade prices. Post-2023 dates for those same stocks match `0.00%` difference.

## Known Raw Data Issues Handled in Preprocessing
- Yahoo Finance includes ~97 non-trading weekday/holiday placeholder rows where PSX was closed; aligning to the **KSE-100 master trading calendar** removes non-trading dates.
- Thinly traded defensive stocks (`NESTLE`, `PAKT`, `COLG`) have 300–500 zero-volume/no-trade days in PSX records (`no_trade = 1` flag).
- `HUBC` and `ENGROH` come from PSX without Yahoo `adj_close`, so any ex-bonus/ex-dividend >10% moves are explicitly audited in `cleaning_log.md`.
