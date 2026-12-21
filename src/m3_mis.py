"""M3: Crash Early-Warning with Item-Specific Minimum Support (MS-Apriori, Labs 6-7)."""

from itertools import combinations
import pandas as pd

from src.config import PROCESSED_DIR, TEST_START, TRAIN_END


def _select_mis_items(baskets: pd.DataFrame, mkt: pd.DataFrame) -> pd.DataFrame:
    """Build compact, readable transaction matrix for MIS rare-event mining (PRD M3)."""
    # Representative stocks across sectors + index + sector BigDrop + Regimes + Pakistan Event Layer + 5-day crash target
    candidates = [
        "KSE100_BigDrop", "KSE100_Drop", "KSE100_Rise", "KSE100_BigRise",
        "OGDC_BigDrop", "PPL_BigDrop", "HBL_BigDrop", "UBL_BigDrop",
        "LUCK_BigDrop", "FFC_BigDrop", "HUBC_BigDrop", "SYS_BigDrop", "TRG_BigDrop",
        "SecBanks_BigDrop", "SecOilExp_BigDrop", "SecCement_BigDrop", "SecTech_BigDrop",
        "Regime_Calm", "Regime_Nervous", "Regime_Panic",
        "Event_BudgetWeek", "Event_SbpDay", "Event_ImfOrShock", "Event_Ramadan",
    ]
    cols = [c for c in candidates if c in baskets.columns]
    df = baskets[cols].copy()

    # Add forward 5-day crash target T_Next5d_BigDrop (from mkt, aligned by date)
    bd5 = mkt.set_index("date")["big_drop_5d"].reindex(df.index)
    df["T_Next5d_BigDrop"] = bd5.fillna(0).eq(1)
    return df.astype(bool)


def _compute_mis_dict(train_df: pd.DataFrame, floor: float = 0.015) -> dict[str, float]:
    """Assign MIS per item via a clear rule:
    - Rare crash/event items (BigDrop, BigRise, Regime_Panic, Event_*): max(floor, 0.35 * freq) capped at 0.03
    - Target T_Next5d_BigDrop: max(floor, 0.35 * freq)
    - Drop/Rise/Nervous: ~0.15 (or 0.6 * freq)
    - Common items (Calm): ~0.35
    """
    freqs = train_df.mean()
    mis = {}
    for col, f in freqs.items():
        if "BigDrop" in col or "BigRise" in col or "Panic" in col or col.startswith("Event_") or col.startswith("T_"):
            mis[col] = round(min(0.03, max(floor, 0.35 * float(f))), 4)
        elif "Calm" in col:
            mis[col] = round(max(0.35, 0.6 * float(f)), 4)
        else:
            mis[col] = round(max(0.15, 0.6 * float(f)), 4)
    return mis


def _ms_apriori(df: pd.DataFrame, mis: dict[str, float], phi: float = 0.25, max_len: int = 3) -> tuple[dict, dict]:
    """Exact Lab 6 MS-Apriori: M -> L -> F1 -> C2 -> F2 -> C3 -> F3."""
    n = len(df)
    sup = {c: float(df[c].sum()) / n for c in df.columns}
    # Step 1: Sort items by MIS ascending (M)
    M = sorted(df.columns, key=lambda c: (mis[c], c))

    # Step 2: Build seed list L
    L = []
    first_mis = None
    for item in M:
        if first_mis is None:
            if sup[item] >= mis[item]:
                L.append(item)
                first_mis = mis[item]
        else:
            if sup[item] >= first_mis:
                L.append(item)

    # Step 3: F1
    F1 = {(item,): sup[item] for item in L if sup[item] >= mis[item]}
    all_F = {1: F1}

    # Step 4: C2 with support-difference constraint phi
    C2 = []
    for i, a in enumerate(L):
        if sup[a] >= mis[a]:
            for b in L[i + 1:]:
                if sup[b] >= mis[a] and abs(sup[b] - sup[a]) <= phi:
                    C2.append((a, b))

    def _count_candidates(cands):
        freq = {}
        for c in cands:
            s = float(df[list(c)].all(axis=1).sum()) / n
            min_mis = min(mis[x] for x in c)
            if s >= min_mis:
                freq[c] = s
        return freq

    F2 = _count_candidates(C2)
    all_F[2] = F2

    # Step 5: C3 -> F3 (MS-candidate-gen with modified pruning)
    if max_len >= 3 and F2:
        f2_list = sorted(F2.keys(), key=lambda t: tuple(M.index(x) for x in t))
        C3 = set()
        for i, c1 in enumerate(f2_list):
            for c2 in f2_list[i + 1:]:
                if c1[:-1] == c2[:-1] and M.index(c1[-1]) < M.index(c2[-1]):
                    if abs(sup[c2[-1]] - sup[c1[-1]]) <= phi:
                        cand = tuple(sorted(set(c1) | set(c2), key=lambda x: M.index(x)))
                        if len(cand) == 3:
                            # Modified pruning rule (Lab 6)
                            keep = True
                            for sub in combinations(cand, 2):
                                sub_t = tuple(sorted(sub, key=lambda x: M.index(x)))
                                if (cand[0] in sub_t) or (mis[cand[1]] == mis[cand[0]]):
                                    if sub_t not in F2:
                                        keep = False
                                        break
                            if keep:
                                C3.add(cand)
        F3 = _count_candidates(sorted(C3))
        all_F[3] = F3
    else:
        all_F[3] = {}

    return all_F, {"M": M, "L": L, "sup": sup}


def run_m3_mis() -> dict:
    """Run Lab 6-7 MIS rare-event mining on TRAIN, evaluate on TEST, and run B3 sensitivity test."""
    baskets = pd.read_csv(PROCESSED_DIR / "baskets.csv", parse_dates=["date"]).set_index("date")
    mkt = pd.read_csv(PROCESSED_DIR / "features_market.csv", parse_dates=["date"])
    tx = _select_mis_items(baskets, mkt)

    train_tx = tx[tx.index <= pd.Timestamp(TRAIN_END)]
    test_tx = tx[tx.index >= pd.Timestamp(TEST_START)]

    mis_base = _compute_mis_dict(train_tx, floor=0.015)
    all_F, meta = _ms_apriori(train_tx, mis_base, phi=0.25, max_len=3)

    # Lab 7 Rule Generation from F2 and F3
    n_train = len(train_tx)
    n_test = len(test_tx)
    itemset_sup = {}
    for k in (1, 2, 3):
        itemset_sup.update(all_F[k])

    def _get_sup(df_slice: pd.DataFrame, items: tuple[str, ...]) -> float:
        if len(df_slice) == 0:
            return 0.0
        return float(df_slice[list(items)].all(axis=1).sum()) / len(df_slice)

    rules = []
    for k in (2, 3):
        for itemset, sup_ab in all_F[k].items():
            min_mis = min(mis_base[x] for x in itemset)
            if sup_ab < min_mis:
                continue
            for con in itemset:
                ant = tuple(x for x in itemset if x != con)
                sup_a = itemset_sup.get(ant) or _get_sup(train_tx, ant)
                sup_c = meta["sup"][con]
                conf = sup_ab / sup_a if sup_a > 0 else 0.0
                lift = conf / sup_c if sup_c > 0 else 1.0
                # Check Lab 7 confidence >= 0.70 OR crash-warning rules with lift >= 1.25
                is_crash_target = con in ("T_Next5d_BigDrop", "KSE100_BigDrop")
                if any(x.startswith("T_") for x in ant):
                    continue
                if conf >= 0.70 or (is_crash_target and conf >= 0.30 and lift >= 1.25):
                    test_a = _get_sup(test_tx, ant)
                    test_ab = _get_sup(test_tx, itemset)
                    test_c = _get_sup(test_tx, (con,))
                    test_conf = test_ab / test_a if test_a > 0 else 0.0
                    test_lift = test_conf / test_c if test_c > 0 else 1.0
                    rules.append({
                        "rule_group": "Warning signs" if con == "T_Next5d_BigDrop" else "These often fall together",
                        "antecedent": " + ".join(ant),
                        "consequent": con,
                        "k": k,
                        "min_mis": round(min_mis, 4),
                        "support": round(sup_ab, 4),
                        "confidence": round(conf, 4),
                        "lift": round(lift, 4),
                        "train_cases": int(round(sup_a * n_train)),
                        "lab7_strict_70": conf >= 0.70,
                        "test_support": round(test_ab, 4),
                        "test_confidence": round(test_conf, 4),
                        "test_lift": round(test_lift, 4),
                        "test_cases": int(round(test_a * n_test)),
                    })

    rules_df = pd.DataFrame(rules).sort_values(["lab7_strict_70", "lift", "confidence"], ascending=[False, False, False])
    rules_df.to_csv(PROCESSED_DIR / "m3_mis_rules.csv", index=False)

    # Save MIS table for documentation
    mis_table = pd.DataFrame([
        {"item": c, "train_freq": round(meta["sup"][c], 4), "mis": mis_base[c], "in_F1": (c,) in all_F[1]}
        for c in meta["M"]
    ])
    mis_table.to_csv(PROCESSED_DIR / "m3_mis_values.csv", index=False)

    # Sensitivity test (Lab 6 B3 style): varying floor & phi
    sens_rows = []
    for fl in (0.01, 0.015, 0.03):
        for ph in (0.15, 0.25, 0.40):
            m_tmp = _compute_mis_dict(train_tx, floor=fl)
            f_tmp, _ = _ms_apriori(train_tx, m_tmp, phi=ph, max_len=3)
            sens_rows.append({
                "mis_floor": fl,
                "phi": ph,
                "F1_count": len(f_tmp[1]),
                "F2_count": len(f_tmp[2]),
                "F3_count": len(f_tmp[3]),
            })
    sens_df = pd.DataFrame(sens_rows)
    sens_df.to_csv(PROCESSED_DIR / "m3_sensitivity.csv", index=False)

    print(f"M3 MIS complete: F1={len(all_F[1])}, F2={len(all_F[2])}, F3={len(all_F[3])}, Rules={len(rules_df)}")
    if len(rules_df):
        print(rules_df.head(8).to_string(index=False))
    return {"rules": rules_df, "mis_table": mis_table, "sensitivity": sens_df}


if __name__ == "__main__":
    run_m3_mis()
