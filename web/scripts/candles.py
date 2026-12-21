"""Generate the replay from the same Stockify snapshot as series.json."""
import csv,json,sys
from pathlib import Path
web=Path(__file__).resolve().parents[1]
data=json.loads((web/'src/data/series.json').read_text())
days=[x['date'] for x in data['KSE100'][-64:]]
symbols={'KSE100':data['KSE100'],**data['stocks']}
bars={s:[] for s in symbols}
for path in sys.argv[1:] or [web.parent/'data/processed'/f'features_{k}.csv' for k in ['market','stocks']]:
 with open(path) as src:
  for row in csv.DictReader(src):
   if row['date'] in days:
    s=row['symbol']
    assert row['date']==days[len(bars[s])]
    factor=float(row['adj_close'])/float(row['close'])
    prices=[round(float(row[k])*factor,2) for k in ('open','high','low','close')]
    assert abs(prices[-1]-symbols[s][-64+len(bars[s])]['close'])<.011
    bars[s].append(prices+[int(float(row['volume']))])
assert all(len(v)==64 for v in bars.values())
(web/'src/data/candles.json').write_text(json.dumps(bars,separators=(',',':')))
