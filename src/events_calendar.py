"""Pakistan Event Layer builder (PRD Section 8.8).

Generates data/processed/events.csv with date, event_type, note and merges
binary event flags onto trading-day DataFrames.
"""

from pathlib import Path
import pandas as pd
from src.config import PROCESSED_DIR


# Historical Pakistan market-moving calendar dates (2018-2026)
FEDERAL_BUDGET_DATES = [
    ("2018-04-27", "Federal Budget FY19 presented"),
    ("2019-06-11", "Federal Budget FY20 presented"),
    ("2020-06-12", "Federal Budget FY21 presented"),
    ("2021-06-11", "Federal Budget FY22 presented"),
    ("2022-06-10", "Federal Budget FY23 presented"),
    ("2023-06-09", "Federal Budget FY24 presented"),
    ("2024-06-12", "Federal Budget FY25 presented"),
    ("2025-06-10", "Federal Budget FY26 presented"),
    ("2026-06-10", "Federal Budget FY27 window"),
]

SBP_MPC_DATES = [
    # 2018
    ("2018-01-26", "SBP MPC rate decision (+25 bps to 6.00%)"),
    ("2018-03-30", "SBP MPC rate decision (hold 6.00%)"),
    ("2018-05-25", "SBP MPC rate decision (+50 bps to 6.50%)"),
    ("2018-07-14", "SBP MPC rate decision (+100 bps to 7.50%)"),
    ("2018-09-29", "SBP MPC rate decision (+100 bps to 8.50%)"),
    ("2018-11-30", "SBP MPC rate decision (+150 bps to 10.00%)"),
    # 2019
    ("2019-01-31", "SBP MPC rate decision (+25 bps to 10.25%)"),
    ("2019-03-29", "SBP MPC rate decision (+50 bps to 10.75%)"),
    ("2019-05-20", "SBP MPC rate decision (+150 bps to 12.25%)"),
    ("2019-07-16", "SBP MPC rate decision (+100 bps to 13.25%)"),
    ("2019-09-16", "SBP MPC rate decision (hold 13.25%)"),
    ("2019-11-22", "SBP MPC rate decision (hold 13.25%)"),
    # 2020
    ("2020-01-28", "SBP MPC rate decision (hold 13.25%)"),
    ("2020-03-17", "SBP emergency MPC (-75 bps to 12.50%)"),
    ("2020-03-24", "SBP emergency MPC (-150 bps to 11.00%)"),
    ("2020-04-16", "SBP emergency MPC (-200 bps to 9.00%)"),
    ("2020-05-15", "SBP emergency MPC (-100 bps to 8.00%)"),
    ("2020-06-25", "SBP emergency MPC (-100 bps to 7.00%)"),
    ("2020-09-21", "SBP MPC rate decision (hold 7.00%)"),
    ("2020-11-23", "SBP MPC rate decision (hold 7.00%)"),
    # 2021
    ("2021-01-22", "SBP MPC rate decision (hold 7.00%)"),
    ("2021-03-19", "SBP MPC rate decision (hold 7.00%)"),
    ("2021-05-28", "SBP MPC rate decision (hold 7.00%)"),
    ("2021-07-27", "SBP MPC rate decision (hold 7.00%)"),
    ("2021-09-20", "SBP MPC rate decision (+25 bps to 7.25%)"),
    ("2021-11-19", "SBP MPC rate decision (+150 bps to 8.75%)"),
    ("2021-12-14", "SBP MPC rate decision (+100 bps to 9.75%)"),
    # 2022
    ("2022-01-24", "SBP MPC rate decision (hold 9.75%)"),
    ("2022-03-08", "SBP MPC rate decision (hold 9.75%)"),
    ("2022-04-07", "SBP emergency MPC (+250 bps to 12.25%)"),
    ("2022-05-23", "SBP MPC rate decision (+150 bps to 13.75%)"),
    ("2022-07-07", "SBP MPC rate decision (+125 bps to 15.00%)"),
    ("2022-08-22", "SBP MPC rate decision (hold 15.00%)"),
    ("2022-10-10", "SBP MPC rate decision (hold 15.00%)"),
    ("2022-11-25", "SBP MPC rate decision (+100 bps to 16.00%)"),
    # 2023
    ("2023-01-23", "SBP MPC rate decision (+100 bps to 17.00%)"),
    ("2023-03-02", "SBP MPC rate decision (+300 bps to 20.00%)"),
    ("2023-04-04", "SBP MPC rate decision (+100 bps to 21.00%)"),
    ("2023-06-12", "SBP MPC rate decision (hold 21.00%)"),
    ("2023-06-26", "SBP emergency MPC (+100 bps to 22.00%)"),
    ("2023-07-31", "SBP MPC rate decision (hold 22.00%)"),
    ("2023-09-14", "SBP MPC rate decision (hold 22.00%)"),
    ("2023-10-30", "SBP MPC rate decision (hold 22.00%)"),
    ("2023-12-12", "SBP MPC rate decision (hold 22.00%)"),
    # 2024
    ("2024-01-29", "SBP MPC rate decision (hold 22.00%)"),
    ("2024-03-18", "SBP MPC rate decision (hold 22.00%)"),
    ("2024-04-29", "SBP MPC rate decision (hold 22.00%)"),
    ("2024-06-10", "SBP MPC rate decision (-150 bps to 20.50%)"),
    ("2024-07-29", "SBP MPC rate decision (-100 bps to 19.50%)"),
    ("2024-09-12", "SBP MPC rate decision (-200 bps to 17.50%)"),
    ("2024-11-04", "SBP MPC rate decision (-250 bps to 15.00%)"),
    ("2024-12-16", "SBP MPC rate decision (-200 bps to 13.00%)"),
    # 2025
    ("2025-01-27", "SBP MPC rate decision (-100 bps to 12.00%)"),
    ("2025-03-10", "SBP MPC rate decision (hold 12.00%)"),
    ("2025-05-05", "SBP MPC rate decision (-100 bps to 11.00%)"),
    ("2025-06-16", "SBP MPC rate decision"),
    ("2025-07-30", "SBP MPC rate decision"),
    ("2025-09-15", "SBP MPC rate decision"),
    ("2025-10-27", "SBP MPC rate decision"),
    ("2025-12-15", "SBP MPC rate decision"),
]

IMF_AND_POLITICAL_EVENTS = [
    ("2018-07-25", "election_political", "Pakistan General Election 2018"),
    ("2019-05-12", "imf_event", "IMF Staff-Level Agreement on USD 6B EFF"),
    ("2019-07-03", "imf_event", "IMF Executive Board approves USD 6B EFF"),
    ("2020-03-16", "circuit_breaker", "COVID-19 market selloff and PSX circuit halt"),
    ("2020-03-19", "circuit_breaker", "COVID-19 PSX market halt triggered"),
    ("2020-03-25", "circuit_breaker", "COVID-19 lockdown volatility"),
    ("2022-04-03", "election_political", "National Assembly dissolution / constitutional crisis"),
    ("2022-04-10", "election_political", "No-confidence vote / government transition"),
    ("2022-07-14", "imf_event", "IMF Staff-Level Agreement on 7th-8th EFF review"),
    ("2022-08-29", "imf_event", "IMF Board approves EFF revival tranche"),
    ("2023-05-09", "election_political", "Major political unrest / arrest shock"),
    ("2023-06-29", "imf_event", "IMF Staff-Level Agreement on USD 3B SBA"),
    ("2023-07-12", "imf_event", "IMF Executive Board approves USD 3B SBA"),
    ("2024-02-08", "election_political", "Pakistan General Election 2024"),
    ("2024-07-12", "imf_event", "IMF Staff-Level Agreement on USD 7B EFF"),
    ("2024-09-25", "imf_event", "IMF Executive Board approves USD 7B EFF"),
    ("2025-03-25", "imf_event", "IMF Staff-Level Agreement on 1st EFF review"),
    ("2025-05-09", "imf_event", "IMF Board review tranche approval"),
]

# Approximate Ramadan windows (start, end inclusive) for Pakistan 2018-2026
RAMADAN_WINDOWS = [
    ("2018-05-17", "2018-06-15"),
    ("2019-05-07", "2019-06-04"),
    ("2020-04-25", "2020-05-23"),
    ("2021-04-14", "2021-05-12"),
    ("2022-04-03", "2022-05-02"),
    ("2023-03-23", "2023-04-21"),
    ("2024-03-12", "2024-04-09"),
    ("2025-03-02", "2025-03-30"),
    ("2026-02-19", "2026-03-20"),
]

# Eid-ul-Fitr and Eid-ul-Azha approximate holiday start dates (to tag post_eid)
EID_ANCHOR_DATES = [
    ("2018-06-16", "Eid-ul-Fitr 2018"),
    ("2018-08-22", "Eid-ul-Azha 2018"),
    ("2019-06-05", "Eid-ul-Fitr 2019"),
    ("2019-08-12", "Eid-ul-Azha 2019"),
    ("2020-05-24", "Eid-ul-Fitr 2020"),
    ("2020-07-31", "Eid-ul-Azha 2020"),
    ("2021-05-13", "Eid-ul-Fitr 2021"),
    ("2021-07-21", "Eid-ul-Azha 2021"),
    ("2022-05-03", "Eid-ul-Fitr 2022"),
    ("2022-07-10", "Eid-ul-Azha 2022"),
    ("2023-04-22", "Eid-ul-Fitr 2023"),
    ("2023-06-29", "Eid-ul-Azha 2023"),
    ("2024-04-10", "Eid-ul-Fitr 2024"),
    ("2024-06-17", "Eid-ul-Azha 2024"),
    ("2025-03-31", "Eid-ul-Fitr 2025"),
    ("2025-06-07", "Eid-ul-Azha 2025"),
    ("2026-03-21", "Eid-ul-Fitr 2026"),
    ("2026-05-27", "Eid-ul-Azha 2026"),
]


def build_events_table(output_path: Path | None = None) -> pd.DataFrame:
    """Create the canonical events.csv table."""
    rows = []
    for d, note in FEDERAL_BUDGET_DATES:
        rows.append({"date": pd.Timestamp(d), "event_type": "budget_day", "note": note})
    for d, note in SBP_MPC_DATES:
        rows.append({"date": pd.Timestamp(d), "event_type": "sbp_day", "note": note})
    for d, etype, note in IMF_AND_POLITICAL_EVENTS:
        rows.append({"date": pd.Timestamp(d), "event_type": etype, "note": note})
    for start, end in RAMADAN_WINDOWS:
        rows.append({"date": pd.Timestamp(start), "event_type": "ramadan_start", "note": f"Ramadan start ({start}..{end})"})
        rows.append({"date": pd.Timestamp(end), "event_type": "ramadan_end", "note": f"Ramadan end ({start}..{end})"})
    for d, note in EID_ANCHOR_DATES:
        rows.append({"date": pd.Timestamp(d), "event_type": "eid_holiday", "note": note})

    events_df = pd.DataFrame(rows).sort_values(["date", "event_type"]).reset_index(drop=True)
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        events_df.to_csv(output_path, index=False)
    return events_df


def add_event_flags(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    """Merge binary Pakistan Event Layer features onto a DataFrame with trading dates."""
    out = df.copy()
    dates = pd.to_datetime(out[date_col]).dt.normalize()

    # is_budget_week: within [-3, +4] calendar days of Federal Budget presentation
    budget_dates = [pd.Timestamp(d) for d, _ in FEDERAL_BUDGET_DATES]
    out["is_budget_week"] = dates.apply(
        lambda x: int(any(pd.Timedelta(days=-3) <= (x - b) <= pd.Timedelta(days=4) for b in budget_dates))
    )

    # is_sbp_day: exact SBP announcement day or next trading day if announced on weekend/evening
    sbp_dates = [pd.Timestamp(d) for d, _ in SBP_MPC_DATES]
    out["is_sbp_day"] = dates.apply(
        lambda x: int(any(pd.Timedelta(days=0) <= (x - s) <= pd.Timedelta(days=2) for s in sbp_dates))
    )

    # is_ramadan: date inside Ramadan window
    ram_ranges = [(pd.Timestamp(s), pd.Timestamp(e)) for s, e in RAMADAN_WINDOWS]
    out["is_ramadan"] = dates.apply(
        lambda x: int(any(s <= x <= e for s, e in ram_ranges))
    )

    # post_eid: within 1..7 calendar days after Eid start (first few post-Eid trading days)
    eid_dates = [pd.Timestamp(d) for d, _ in EID_ANCHOR_DATES]
    out["post_eid"] = dates.apply(
        lambda x: int(any(pd.Timedelta(days=1) <= (x - e) <= pd.Timedelta(days=7) for e in eid_dates))
    )

    # is_imf_or_shock: within [0, +2] days of IMF / major political / circuit breaker dates
    shock_dates = [pd.Timestamp(d) for d, _, _ in IMF_AND_POLITICAL_EVENTS]
    out["is_imf_or_shock"] = dates.apply(
        lambda x: int(any(pd.Timedelta(days=0) <= (x - s) <= pd.Timedelta(days=2) for s in shock_dates))
    )

    return out


if __name__ == "__main__":
    df_ev = build_events_table(PROCESSED_DIR / "events.csv")
    print(f"Saved {len(df_ev)} events to {PROCESSED_DIR / 'events.csv'}")
