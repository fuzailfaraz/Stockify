"""M2: Co-movement and Next-Day Association Rules (Labs 3-4)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules

from src.config import FIGURES_DIR, PROCESSED_DIR, TEST_START, TRAIN_END


def _eval_rule_on_slice(basket: pd.DataFrame, ant: frozenset, con: frozenset) -> dict:
    """Evaluate support, confidence, lift of a rule on a given boolean basket slice."""
    n = len(basket)
    if n == 0:
        return {"support": 0.0, "confidence": 0.0, "lift": 1.0, "cases": 0}
    a_mask = basket[list(ant)].all(axis=1)
    c_mask = basket[list(con)].all(axis=1)
    ac_mask = a_mask & c_mask
    sup_a = float(a_mask.mean())
    sup_c = float(c_mask.mean())
    sup_ac = float(ac_mask.mean())
    conf = sup_ac / sup_a if sup_a > 0 else 0.0
    lift = conf / sup_c if sup_c > 0 else 1.0
    return {
        "support": round(sup_ac, 4),
        "confidence": round(conf, 4),
        "lift": round(lift, 4),
        "cases": int(a_mask.sum()),
    }


def _format_itemset(s: frozenset) -> str:
    return ", ".join(sorted(str(x) for x in s))


def run_m2_rules() -> dict:
    """Mine same-day co-movement and next-day predictive rules on TRAIN and verify on TEST."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    baskets = pd.read_csv(PROCESSED_DIR / "baskets.csv", parse_dates=["date"]).set_index("date").astype(bool)
    pred_baskets = pd.read_csv(PROCESSED_DIR / "baskets_predictive.csv", parse_dates=["date"]).set_index("date").astype(bool)

    # --- 1. Same-day Co-Movement Rules (fit Apriori on TRAIN period only) ---
    train_b = baskets[baskets.index <= pd.Timestamp(TRAIN_END)]
    test_b = baskets[baskets.index >= pd.Timestamp(TEST_START)]

    # Keep stock/index/sector Rise/Drop/BigDrop/BigRise + Regime items for meaningful co-movement
    keep_cols = [c for c in train_b.columns if not c.endswith("_Flat")]
    freq_same = apriori(train_b[keep_cols], min_support=0.05, use_colnames=True, max_len=3)
    rules_same = association_rules(freq_same, metric="confidence", min_threshold=0.50)
    rules_same = rules_same[rules_same["lift"] >= 1.20].sort_values("lift", ascending=False).copy()

    # Keep single-consequent rules for clean layman readability, evaluate on TEST
    rules_same = rules_same[rules_same["consequents"].apply(len) == 1].copy()
    test_stats = [
        _eval_rule_on_slice(test_b[keep_cols], row["antecedents"], row["consequents"])
        for _, row in rules_same.iterrows()
    ]
    rules_same["antecedents_str"] = rules_same["antecedents"].apply(_format_itemset)
    rules_same["consequents_str"] = rules_same["consequents"].apply(_format_itemset)
    rules_same["test_support"] = [s["support"] for s in test_stats]
    rules_same["test_confidence"] = [s["confidence"] for s in test_stats]
    rules_same["test_lift"] = [s["lift"] for s in test_stats]
    rules_same["test_cases"] = [s["cases"] for s in test_stats]

    save_cols = [
        "antecedents_str", "consequents_str", "support", "confidence", "lift",
        "test_support", "test_confidence", "test_lift", "test_cases",
    ]
    rules_same[save_cols].head(100).to_csv(PROCESSED_DIR / "m2_comovement_rules.csv", index=False)

    # Lab 4 Contrast: High confidence but lift ~ 1.0 (e.g. Flat rules)
    freq_all = apriori(train_b, min_support=0.05, use_colnames=True, max_len=2)
    rules_all = association_rules(freq_all, metric="confidence", min_threshold=0.45)
    trivial = rules_all[(rules_all["lift"] >= 0.95) & (rules_all["lift"] <= 1.05)].sort_values("confidence", ascending=False)
    trivial_out = pd.DataFrame({
        "antecedents_str": trivial["antecedents"].apply(_format_itemset),
        "consequents_str": trivial["consequents"].apply(_format_itemset),
        "support": trivial["support"].round(4),
        "confidence": trivial["confidence"].round(4),
        "lift": trivial["lift"].round(4),
    }).head(10)
    trivial_out.to_csv(PROCESSED_DIR / "m2_trivial_high_conf_low_lift.csv", index=False)

    # --- 2. Next-Day Predictive Rules (Y_* -> T_KSE100_*) ---
    train_p = pred_baskets[pred_baskets.index <= pd.Timestamp(TRAIN_END)]
    test_p = pred_baskets[pred_baskets.index >= pd.Timestamp(TEST_START)]

    # Use focused predictive columns (drop Flat for cleaner signal)
    p_cols = [c for c in train_p.columns if not c.endswith("_Flat")]
    freq_pred = apriori(train_p[p_cols], min_support=0.03, use_colnames=True, max_len=3)
    rules_pred = association_rules(freq_pred, metric="confidence", min_threshold=0.35)
    # Keep strictly Y_* antecedents -> single T_KSE100_* consequent
    rules_pred = rules_pred[
        rules_pred["antecedents"].apply(lambda s: all(str(x).startswith("Y_") for x in s))
        & rules_pred["consequents"].apply(lambda s: len(s) == 1 and all(str(x).startswith("T_KSE100_") for x in s))
        & (rules_pred["lift"] >= 1.20)
    ].sort_values(["lift", "confidence"], ascending=False).copy()

    p_test_stats = [
        _eval_rule_on_slice(test_p[p_cols], row["antecedents"], row["consequents"])
        for _, row in rules_pred.iterrows()
    ]
    rules_pred["antecedents_str"] = rules_pred["antecedents"].apply(_format_itemset)
    rules_pred["consequents_str"] = rules_pred["consequents"].apply(_format_itemset)
    rules_pred["test_support"] = [s["support"] for s in p_test_stats]
    rules_pred["test_confidence"] = [s["confidence"] for s in p_test_stats]
    rules_pred["test_lift"] = [s["lift"] for s in p_test_stats]
    rules_pred["test_cases"] = [s["cases"] for s in p_test_stats]
    rules_pred[save_cols].head(50).to_csv(PROCESSED_DIR / "m2_predictive_rules.csv", index=False)

    # Lab 3 Scatter plot: Support vs Confidence colored by Lift
    fig, ax = plt.subplots(figsize=(8.5, 5))
    plot_df = rules_same.head(300)
    sc = ax.scatter(plot_df["support"], plot_df["confidence"], c=plot_df["lift"], cmap="viridis", alpha=0.75, s=40)
    plt.colorbar(sc, ax=ax, label="Lift")
    ax.axhline(0.5, color="gray", linestyle="--", linewidth=0.8)
    ax.set_title("M2 Association Rules: Support vs. Confidence (Colored by Lift)")
    ax.set_xlabel("Support (Train)")
    ax.set_ylabel("Confidence (Train)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "m2_rules_scatter.png", dpi=150)
    plt.close(fig)

    print(f"M2 Rules complete: {len(rules_same)} same-day rules (lift>=1.2), {len(rules_pred)} next-day predictive rules.")
    print("\nTop 5 Co-movement Rules:")
    print(rules_same[save_cols].head(5).to_string(index=False))
    print("\nTop 5 Predictive Rules:")
    print(rules_pred[save_cols].head(5).to_string(index=False))
    return {"comovement": rules_same, "predictive": rules_pred, "trivial": trivial_out}


if __name__ == "__main__":
    run_m2_rules()
