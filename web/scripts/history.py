"""Refresh the per-stock timeline extensions from Stockify's processed features."""
import csv, json, math, pathlib, sys
web = pathlib.Path(__file__).resolve().parents[1]
series = json.loads((web / 'src/data/series.json').read_text())
kse_dates = [r['date'] for r in series['KSE100']]
history = {s: {} for s in series['stocks']}
def value(row, key, scale=1):
    return round(float(row[key])*scale, 2) if row[key] else None
with open(sys.argv[1] if len(sys.argv)>1 else web.parent / 'data/processed/features_stocks.csv') as source:
    for r in csv.DictReader(source):
        history[r['symbol']][r['date']] = [value(r,'adj_close'),value(r,'ret',100),value(r,'sma10'),value(r,'ema10'),value(r,'vol20',100*math.sqrt(252))]
for s, by_date in history.items():
    rows = [by_date.get(d, [None, None, None, None, None]) for d in kse_dates]
    for r, p in zip(rows[-260:], series['stocks'][s]):
        if r[0] is not None and p['close'] is not None:
            assert abs(r[0] - p['close']) < .011, f"{s}: {r[0]} vs {p['close']}"
    (web / 'public/history'/f'{s}.json').write_text(json.dumps(rows, separators=(',',':'),allow_nan=False))
