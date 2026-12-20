"""M4: Sequence Mining, Transition Heatmap, 3/4-grams, and Funnel Analysis (Lab 5)."""

from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import EVENT_LABELS, FIGURES_DIR, PROCESSED_DIR, TEST_START, TRAIN_END


def _ngram_table(seq: list[str], n: int, window_size: int = 30) -> pd.DataFrame:
    """Count contiguous n-grams and overlapping 30-day window support (Lab 5)."""
    ngrams = [tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)]
    counts = Counter(ngrams)
    windows = [seq[i:i + window_size] for i in range(len(seq) - window_size + 1)]
    win_sets = []
    for w in windows:
        win_sets.append({tuple(w[j:j + n]) for j in range(len(w) - n + 1)})

    rows = []
    n_win = max(len(windows), 1)
    for ng, cnt in counts.most_common():
        win_cnt = sum(1 for ws in win_sets if ng in ws)
        rows.append({
            "sequence": " -> ".join(ng),
            "ends_with": ng[-1],
            "count": cnt,
            "window_support": round(win_cnt / n_win, 4),
        })
    return pd.DataFrame(rows)


def run_m4_sequences() -> dict:
    """Run Lab 5 sequence mining on KSE-100 daily states and sector leading 3-grams."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"]).sort_values("date")
    mkt = mkt.dropna(subset=["event"]).copy()

    train_seq = mkt[mkt["date"] <= pd.Timestamp(TRAIN_END)]["event"].tolist()
    test_seq = mkt[mkt["date"] >= pd.Timestamp(TEST_START)]["event"].tolist()
    full_seq = mkt["event"].tolist()

    # 1. Bigram transition matrix P(next | current) on TRAIN
    bigram_counts = pd.DataFrame(0, index=EVENT_LABELS, columns=EVENT_LABELS, dtype=int)
    for a, b in zip(train_seq[:-1], train_seq[1:]):
        if a in EVENT_LABELS and b in EVENT_LABELS:
            bigram_counts.loc[a, b] += 1

    trans_prob = bigram_counts.div(bigram_counts.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    trans_prob.to_csv(PROCESSED_DIR / "m4_transition_matrix.csv")

    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    sns.heatmap(trans_prob, annot=True, fmt=".2f", cmap="YlGnBu", ax=ax, vmin=0, vmax=0.5)
    ax.set_title("M4 Sequences: KSE-100 Next-Day Transition Probability P(Next | Today)")
    ax.set_xlabel("Next Trading Day State")
    ax.set_ylabel("Current Trading Day State")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m4_transition_heatmap.png", dpi=150)
    plt.close(fig)

    # 2. Contiguous 3-grams and 4-grams (on TRAIN, plus those ending in BigDrop)
    ng3 = _ngram_table(train_seq, 3, window_size=30)
    ng4 = _ngram_table(train_seq, 4, window_size=30)
    ng3.to_csv(PROCESSED_DIR / "m4_3grams.csv", index=False)
    ng4.to_csv(PROCESSED_DIR / "m4_4grams.csv", index=False)

    crash_3grams = ng3[ng3["ends_with"] == "BigDrop"].head(15)
    crash_4grams = ng4[ng4["ends_with"] == "BigDrop"].head(15)
    crash_3grams.to_csv(PROCESSED_DIR / "m4_3grams_ending_bigdrop.csv", index=False)

    # 3. Funnel analysis: after 3 falling days (Drop or BigDrop), what happens on day 4?
    def _funnel(seq: list[str], split_name: str) -> dict:
        falls = {"Drop", "BigDrop"}
        rises = {"Rise", "BigRise"}
        total, next_rise, next_fall, next_flat = 0, 0, 0, 0
        for i in range(len(seq) - 3):
            if seq[i] in falls and seq[i + 1] in falls and seq[i + 2] in falls:
                total += 1
                d4 = seq[i + 3]
                if d4 in rises:
                    next_rise += 1
                elif d4 in falls:
                    next_fall += 1
                else:
                    next_flat += 1
        return {
            "split": split_name,
            "3_fall_cases": total,
            "day4_rise_pct": round(next_rise / max(total, 1) * 100, 2),
            "day4_fall_pct": round(next_fall / max(total, 1) * 100, 2),
            "day4_flat_pct": round(next_flat / max(total, 1) * 100, 2),
        }

    funnel_df = pd.DataFrame([
        _funnel(train_seq, "Train (2018-2023)"),
        _funnel(test_seq, "Test (2025-2026)"),
        _funnel(full_seq, "Full (2018-2026)"),
    ])
    funnel_df.to_csv(PROCESSED_DIR / "m4_funnel_3drops.csv", index=False)

    # 4. Sector "which sector falls first" 3-day sequence (Appendix A 19.6)
    sec_cols = [c for c in mkt.columns if c.startswith("sec_ret_") and c != "sec_ret_Others"]
    train_mkt = mkt[mkt["date"] <= pd.Timestamp(TRAIN_END)].dropna(subset=sec_cols).reset_index(drop=True)
    lead_counts = Counter()
    for i in range(len(train_mkt) - 1):
        if train_mkt.loc[i + 1, "event"] == "BigDrop":
            worst_sec_t = train_mkt.loc[i, sec_cols].idxmin().replace("sec_ret_", "")
            worst_sec_t1 = train_mkt.loc[i + 1, sec_cols].idxmin().replace("sec_ret_", "")
            lead_counts[(worst_sec_t, worst_sec_t1, "KSE100_BigDrop")] += 1
    sec_seq_df = pd.DataFrame(
        [{"prev_day_weakest_sector": a, "crash_day_weakest_sector": b, "target": c, "count": cnt}
         for (a, b, c), cnt in lead_counts.most_common(12)]
    )
    sec_seq_df.to_csv(PROCESSED_DIR / "m4_sector_crash_sequences.csv", index=False)

    print("M4 Sequences complete:")
    print(funnel_df.to_string(index=False))
    print("\nTop 3-grams ending in BigDrop:")
    print(crash_3grams.head(5).to_string(index=False))
    return {"transition": trans_prob, "funnel": funnel_df, "crash_3grams": crash_3grams, "crash_4grams": crash_4grams}


if __name__ == "__main__":
    run_m4_sequences()
