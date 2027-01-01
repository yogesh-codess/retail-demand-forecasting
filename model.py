"""Recursive, multi-series forecasting and expanding-window evaluation."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

LAGS = (1, 7, 14, 28)
HORIZON = 28

def features(date, sku_idx, history, promo):
    if len(history) < 28:
        raise ValueError("Need at least 28 historical observations")
    day = date.dayofweek
    year_day = date.dayofyear
    return [sku_idx, promo, np.sin(2*np.pi*day/7), np.cos(2*np.pi*day/7),
            np.sin(2*np.pi*year_day/365.25), np.cos(2*np.pi*year_day/365.25),
            *[history[-lag] for lag in LAGS], np.mean(history[-7:]), np.mean(history[-28:])]

def fit(train):
    ids = {sku: i for i, sku in enumerate(sorted(train.sku.unique()))}
    X, y = [], []
    for sku, group in train.groupby("sku"):
        hist = []
        for row in group.sort_values("date").itertuples():
            if len(hist) >= 28:
                X.append(features(row.date, ids[sku], hist, row.promo))
                y.append(row.units)
            hist.append(row.units)
    model = HistGradientBoostingRegressor(max_iter=150, max_leaf_nodes=15,
                                          l2_regularization=2, random_state=42)
    model.fit(X, y)
    return model, ids

def forecast(train, future, fitted):
    """future contains only date, sku and known-ahead promotions: no actual units."""
    model, ids = fitted
    rows = []
    for sku, group in future.groupby("sku"):
        hist = train.loc[train.sku == sku].sort_values("date").units.tolist()
        baseline = hist.copy()
        for row in group.sort_values("date").itertuples():
            pred = max(0., float(model.predict([features(row.date, ids[sku], hist, row.promo)])[0]))
            naive = float(baseline[-7])
            rows.append((row.date, sku, pred, naive))
            hist.append(pred)
            baseline.append(naive)
    return pd.DataFrame(rows, columns=["date", "sku", "forecast", "seasonal_naive"])

def fold(df, cutoff, horizon=HORIZON):
    train = df[df.date < cutoff]
    actual = df[(df.date >= cutoff) & (df.date < cutoff + pd.Timedelta(days=horizon))]
    if train.empty or len(actual) != horizon*df.sku.nunique():
        raise ValueError("Incomplete backtest window")
    predicted = forecast(train, actual[["date", "sku", "promo"]], fit(train))
    return predicted.merge(actual, on=["date", "sku"], validate="one_to_one")

def metrics(frame, column):
    errors = frame[column] - frame.units
    denom = frame.units.abs().sum()
    return {"mae": float(errors.abs().mean()), "rmse": float(np.sqrt((errors**2).mean())),
            "wape": float(errors.abs().sum()/denom) if denom else None,
            "bias": float(errors.mean())}

def evaluate(df):
    final = df.date.max() - pd.Timedelta(days=HORIZON-1)
    calibration = pd.concat([fold(df, final-pd.Timedelta(days=i*HORIZON)) for i in (3,2,1)])
    radius = float(np.quantile(abs(calibration.forecast-calibration.units), .9))
    test = fold(df, final)
    test["lower"] = (test.forecast-radius).clip(lower=0)
    test["upper"] = test.forecast+radius
    coverage = ((test.units >= test.lower) & (test.units <= test.upper)).mean()
    summary = {"training_cutoff": str(final.date()), "horizon": HORIZON,
               "calibration_windows": 3, "calibration_rows": len(calibration),
               "test_rows": len(test), "model": metrics(test,"forecast"),
               "seasonal_naive": metrics(test,"seasonal_naive"),
               "interval_radius": radius, "interval_empirical_coverage": float(coverage)}
    return test, summary

def next_forecast(df, days=HORIZON):
    dates = pd.date_range(df.date.max()+pd.Timedelta(days=1), periods=days)
    future = pd.DataFrame([(d,s,0) for s in df.sku.unique() for d in dates],
                          columns=["date","sku","promo"])
    return forecast(df, future, fit(df))
