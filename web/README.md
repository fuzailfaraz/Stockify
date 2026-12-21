# Stockify web

Next.js 15, React 19, TypeScript and Tailwind CSS 4. Three.js runs in a dynamically loaded client component. Fonts, chart code and data ship with the site.

## Run

Use Node 22 or 24 and npm in this directory.

```sh
npm ci
npm run dev
```

## Verify and serve the production build

```sh
npm run typecheck
npm run build
npm start
```

The static export lives in `out/`. Serve its contents from the origin root. On Hatchable, upload the output under `public/`, preserving the paths and binary files. The server does not run the Next build. Keep the historical data and any application code from the same release together.

## Data provenance

This frontend uses the [Stockify source repository](https://github.com/fuzailfaraz/Stockify/tree/9813e82013cebb7f0584363db3e0ef527af0f22c). The original three JSON files and `src/lib/types.ts` are unchanged. The source is a historical snapshot through 18 December 2026. The market tape is interactive and shows the latest close and 28-session traces. It has no live exchange connection.

The index history contains 2,221 dates. The stock data in `series.json` covers the last 260 sessions. Additional history for each stock is loaded on selection from `public/history/SYMBOL.json`. It is aligned to the KSE100 calendar. Each record holds adjusted close, daily return in percent, SMA10, EMA10 and annualized 20-day volatility in percent. The original 260 rows take precedence for fields they contain. Event and IQR flags describe the market.

When refreshing the source dataset, regenerate these extensions with the matching Stockify features file before building.

```sh
python3 scripts/history.py ../data/processed/features_stocks.csv
```

The converter verifies the dates and overlapping adjusted closes. Index beta is one, and index mean return and volatility use a 252-day annualization convention. The terrain is an interpolated visual aid. Individual beacons represent the measured values. The model and rule views use the supplied evaluations without retraining.

## Interaction checks

- Use / to open the ticker search, or select a tape row. Compare the report, timeline, nearest neighbors, rule ranking and MAE for KSE100, PSO and NESTLE.
- Rotate or zoom the terrain, select a beacon, and use reset. Expand a view and press Escape to restore it.
- Change the language on the report, open its evidence and inspect the baseline.
- Use timeline arrow keys to inspect dates, change metrics or ranges and toggle event layers.
- Hover a trajectory, filter a personality group and use its symbol to return to the report.
- Repeat with reduced motion and disabled WebGL. The canvas painter uses the same coordinates and camera as the WebGL path.

Educational research only. No investment recommendation.

## Motion and playback

- Switch between Market terrain and Risk orbit with the control above the 3D view. Orbit radius is 2.25 + 3.6 × √(five-session crash probability). KSE100 is the reference center. Height follows annualized return and angle orders companies by beta.
- Drag the scenes to rotate and select points to explore. The camera pauses while inspecting a symbol. Particle motion illustrates direction along a path. It does not represent streaming market data.
- The play/pause control in each scene changes automatic animation throughout the dashboard for this browser session. Reduced-motion preferences start the scenes paused. An explicit timeline replay separately animates the selected window and pauses when it goes off screen.
- The rule explorer shows filtered associations with their train or test confidence. Use the arrows for adjacent rules. Model selection changes the radar chart with the majority baseline outlined for comparison.

The default Price replay visual uses a perspective projection of solid candles, volume columns, and a five-session mean. The historical replay advances through 60 sessions with four earlier closes for the initial moving average. Reports always show the dataset's latest close. Regenerate the data with python3 scripts/candles.py from web/ in the full Stockify checkout. Pass the market and stock feature CSV paths explicitly if they live elsewhere.
