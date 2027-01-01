# Retail Demand Forecasting

An end-to-end inventory-planning case study: predict daily unit demand for six products, compare against a seasonal baseline, evaluate future forecasts honestly and explore results in a self-contained HTML dashboard.

## Run (Windows PowerShell, Python 3.11 or 3.12)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Start-Process artifacts\dashboard.html
```

Linux/macOS: use `python3 -m venv .venv` and `.venv/bin/python`.

## Approach

- Six simulated SKU time series; 730 days of daily demand, seasonality, promotion effects and Poisson noise. **Synthetic demonstration, not real store sales.**
- Calendar features, lagged demand and rolling averages; no future actuals are used.
- HistGradientBoostingRegressor vs a seven-day seasonal naive baseline.
- Three historical 28-day calibration windows, followed by a separate 28-day holdout. Both models recursively forecast the entire horizon (rather than consuming held-out actuals).
- Empirical prediction bands from calibration residuals; report test coverage, MAE, RMSE, WAPE and bias.
- Final model refits on all observations and produces a no-promotion scenario for the next 28 days.

## Use your own data

`python main.py --csv daily_sales.csv`

| Column | Meaning |
|---|---|
| date | daily date |
| sku | non-empty product identifier |
| units | observed nonnegative unit demand |
| promo | 0/1 promotion flag, known in advance for backtesting |

Every SKU must have the same contiguous dates (at least 150 days); fill missing observations only after investigating their cause. Stockouts may censor actual demand. No real business performance is claimed.

## Outputs

- `artifacts/metrics.json`: actual measured holdout score and calibration metadata.
- `artifacts/backtest.csv`: aligned model, baseline, actual and empirical bands.
- `artifacts/future.csv`: future scenario.
- `artifacts/dashboard.html`: offline interactive SKU/forecast explorer.

Tests cover data gaps, deterministic simulation, feature lags, future leakage, intervals and forecast dates. GitHub Actions runs tests and the full workflow on Python 3.11 and 3.12.

## Limitations

Forecast accuracy on simulated series does not establish real retail performance. No stockouts, returns, price elasticity, supply constraints or hierarchical reconciliation. Promotion flags in the historical holdout are assumed to be known when the forecast is issued. Uncertainty bands are empirical, not guaranteed.

## Verified local demonstration

| Metric (28-day holdout) | Gradient boosting | Seasonal naive |
|---|---:|---:|
| MAE (units) | 8.48 | 10.93 |
| RMSE (units) | 10.54 | 13.48 |
| WAPE | 9.31% | 12.00% |

6 of 6 local tests passed. 4,380 synthetic observations across 6 SKUs; empirical test band coverage 88.69%. These results are measured on the deterministic simulated data, not real retail sales.

Full measured metrics: [demo_metrics.json](reports/demo_metrics.json). Local runtime versions: [environment.json](reports/environment.json). [GitHub Actions verification](https://github.com/yogesh-codess/retail-demand-forecasting/actions/runs/53084897189): dependency installation, tests and the complete training workflow passed on Python 3.11 and 3.12.
