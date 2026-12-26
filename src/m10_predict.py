"""M10: will each stock be higher after 1 or 5 trading days? (classification)"""
import json
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from pathlib import Path
from src.config import PROCESSED_DIR

ROOT_DIR = Path(__file__).resolve().parent.parent
from src.splits import chronological_split

FEATURES = ["ret", "ret2", "ret5", "vol5", "vol20", "vol_ratio", "sma_gap",
            "ema_gap", "mkt_ret", "mkt_vol20", "day_of_week", "regime_code"]

EXTERNAL = ["brent_ret", "usdpkr_ret", "sbp_rate"]

def add_external(df):
    """Join macro data from strictly earlier dates, so nothing is known too early."""
    raw = PROCESSED_DIR.parent / "raw"
    df = df.sort_values("date")
    for file, col, new in [("EXT_BRENT", "close", "brent_ret"), ("EXT_USDPKR", "close", "usdpkr_ret"),
                           ("EXT_SBP_POLICY_RATE", "rate", "sbp_rate")]:
        x = pd.read_csv(raw / f"{file}.csv", parse_dates=["date"]).sort_values("date")
        x[new] = x[col] if new == "sbp_rate" else x[col].pct_change(fill_method=None)
        x["date"] = x["date"].astype(df["date"].dtype)
        df = pd.merge_asof(df, x[["date", new]].dropna(), on="date", allow_exact_matches=False)
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)

def auc(m, d, cols):
    return float(roc_auc_score(d.y, m.predict_proba(d[cols])[:, 1]))

def evaluate(known):
    """Pick model and feature set on validation AUC, then score the test period."""
    train, val, test = chronological_split(known)
    train = train[train.label_date < val.date.min()]
    val = val[val.label_date < test.date.min()]
    tried = {}
    for label, cols in [("price only", FEATURES), ("price + macro", FEATURES + EXTERNAL)]:
        for n, m in models().items():
            m.fit(train[cols], train.y)
            tried[(n, label)] = (auc(m, val, cols), m, cols)
    best = max(tried, key=lambda k: tried[k][0])
    _, model, cols = tried[best]
    pred = model.predict(test[cols])
    tn, fp, fn, tp = confusion_matrix(test.y, pred, labels=[0, 1]).ravel()
    if best[0] == "Random Forest":
        imp = model[-1].feature_importances_
    else:
        imp = abs(model[-1].coef_[0])
        imp = imp / imp.sum()
    compare = {l: round(auc(tried[(best[0], l)][1], test, tried[(best[0], l)][2]), 3)
               for l in ("price only", "price + macro")}
    stats = {"model": best[0], "features": best[1], "auc": round(auc(model, test, cols), 3),
             "matrix": [int(tn), int(fp), int(fn), int(tp)], "compare": compare,
             "importance": sorted([[c, round(float(v), 3)] for c, v in zip(cols, imp)], key=lambda t: -t[1])[:6]}
    return stats, train, test, pred, cols

def models():
    return {
        "Logistic Regression": make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)),
        "Random Forest": make_pipeline(SimpleImputer(), RandomForestClassifier(200, max_depth=4, min_samples_leaf=100, random_state=42, n_jobs=-1)),
    }

def relative(df, h):
    """Will a stock do better than the middle stock over the next h days?"""
    base = ["ret", "ret2", "ret5", "vol5", "vol20", "vol_ratio", "sma_gap", "ema_gap"]
    # compare every input with the other stocks on the same day
    x = df[base] - df.groupby("date")[base].transform("median")
    g = df.groupby("symbol")
    change = g["adj_close"].shift(-h) / df["adj_close"] - 1
    mid = change.groupby(df.date).transform("median")
    d = x.assign(symbol=df.symbol, date=df.date, label_date=g["date"].shift(-h),
                 y=(change > mid).astype(float).where(change.notna()))
    known = d.dropna(subset=["y"])
    train, val, test = chronological_split(known)
    train = train[train.label_date < val.date.min()]
    val = val[val.label_date < test.date.min()]
    fitted = {n: m.fit(train[base], train.y) for n, m in models().items()}
    name = max(fitted, key=lambda n: auc(fitted[n], val, base))
    final = models()[name].fit(known[base], known.y)
    latest = d[d.date == d.date.max()]
    probs = final.predict_proba(latest[base])[:, 1]
    order = sorted(zip(latest.symbol, probs), key=lambda t: -t[1])
    return {"model": name, "auc": round(auc(fitted[name], test, base), 3),
            "rank": {sym: i + 1 for i, (sym, _) in enumerate(order)}}

def run():
    df = pd.read_csv(PROCESSED_DIR / "features_stocks.csv", parse_dates=["date"])
    df = add_external(df.drop(columns=EXTERNAL, errors="ignore"))
    out = {}
    for h in (1, 5):
        g = df.groupby("symbol")
        future = g["adj_close"].shift(-h)
        change = future / df["adj_close"] - 1
        d = df.assign(y=(change > 0).astype(float).where(future.notna()), label_date=g["date"].shift(-h))
        known = d.dropna(subset=["y"])
        stats, train, test, pred, cols = evaluate(known)
        hit = pred == test.y
        majority = float(train.y.mode()[0])
        final = models()[stats["model"]].fit(known[cols], known.y)
        latest = d.groupby("symbol").tail(1)
        rows = []
        for (_, r), p in zip(latest.iterrows(), final.predict_proba(latest[cols])[:, 1]):
            m = test.symbol == r.symbol
            rows.append({"symbol": r.symbol, "date": str(r.date.date()), "prob_up": round(float(p), 3),
                         "accuracy": round(float(hit[m].mean()), 3),
                         "baseline": round(float((test.y[m] == majority).mean()), 3), "tests": int(m.sum())})
        # large move: bigger than 70% of that stock's moves in the training period
        cut = df.symbol.map(change[df.date <= train.date.max()].abs().groupby(df.symbol).quantile(0.7))
        big = d.assign(y=(change.abs() > cut).astype(float).where(future.notna() & cut.notna()))
        out[str(h)] = {**stats, "accuracy": round(float(hit.mean()), 3),
                       "baseline": round(float((test.y == majority).mean()), 3), "rows": rows,
                       "relative": relative(df, h), "big": evaluate(big.dropna(subset=["y"]))[0]}
        print(h, "direction", stats["auc"], stats["compare"], "| big move", out[str(h)]["big"]["auc"], out[str(h)]["big"]["compare"])
    for h in out:
        print(h, "relative", out[h]["relative"])
    (ROOT_DIR / "web/src/data/predictions.json").write_text(json.dumps(out))

if __name__ == "__main__":
    run()
