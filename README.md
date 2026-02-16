# TTF Technical-Analysis ML (Bloomberg / xbbg)

This workspace pulls **TTF futures (generic contracts)** from Bloomberg via `xbbg`, engineers technical-analysis + curve features, trains a simple ML model, runs a walk-forward backtest, and saves charts to `output/`.

## Prereqs
- Bloomberg Terminal or B-PIPE running (default connection `localhost:8194`)
- Python packages: `xbbg`, `blpapi`, `pandas`, `numpy`, `scikit-learn`, `matplotlib`

## Run
From the repo root:

```powershell
python run_ttf_ml.py
```

Useful options:
```powershell
python run_ttf_ml.py --start 2016-01-01 --end 2026-02-16
python run_ttf_ml.py --tickers "TZT1 Comdty,TZT2 Comdty,TZT3 Comdty,TZT4 Comdty,TZT5 Comdty,TZT6 Comdty"
python run_ttf_ml.py --retrain-every 20
python run_ttf_ml.py --benchmark "SPX Index"
python run_ttf_ml.py --benchmark ""   # disable benchmark
python run_ttf_ml.py --refresh-cache
python run_ttf_ml.py --offline   # synthetic data (for smoke testing without Bloomberg)
```

## Outputs
- `output/data/`:
  - `raw_bdh.parquet` (Bloomberg daily history)
  - `features.parquet` (feature matrix + targets)
  - `predictions.parquet` (probabilities, positions, returns, equity)
- `output/charts/`:
  - `price_and_signals.png`
  - `equity_curve.png`
  - `drawdown.png`
  - `confusion_matrix.png`
  - `feature_importance.png`
- `output/metrics.json` (key metrics)
