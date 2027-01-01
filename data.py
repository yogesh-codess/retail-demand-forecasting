"""Offline reproducible demo data and strict input contract."""
import numpy as np
import pandas as pd

COLUMNS = ["date", "sku", "units", "promo"]

def simulate(days=730, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2023-01-01", periods=days, freq="D")
    rows = []
    for i in range(6):
        promo = rng.binomial(1, .12, days)
        time = np.arange(days)
        mean = (35 + 12*i + .025*time
                + 7*np.sin(2*np.pi*time/7) + 6*np.cos(2*np.pi*time/365)
                + promo*(10+i*2))
        units = rng.poisson(np.maximum(mean, 1))
        rows.extend(zip(dates, [f"SKU-{i+1:02}"]*days, units, promo))
    return validate(pd.DataFrame(rows, columns=COLUMNS))


def validate(frame):
    if not set(COLUMNS).issubset(frame.columns):
        raise ValueError(f"Required columns: {COLUMNS}")
    df = frame[COLUMNS].copy()
    df["date"] = pd.to_datetime(df.date, errors="raise").dt.normalize()
    df["units"] = pd.to_numeric(df.units, errors="raise")
    df["promo"] = pd.to_numeric(df.promo, errors="raise")
    if df.isna().any().any() or not np.isfinite(df.units).all() or (df.units < 0).any():
        raise ValueError("Missing or invalid observations")
    if not df.promo.isin([0, 1]).all() or df.duplicated(["date", "sku"]).any():
        raise ValueError("Promo must be 0/1, dates unique per SKU")
    df["sku"] = df.sku.astype(str)
    dates = pd.date_range(df.date.min(), df.date.max(), freq="D")
    if len(dates) < 150:
        raise ValueError("Provide at least 150 days of history")
    for _, group in df.groupby("sku"):
        if not pd.DatetimeIndex(group.date.sort_values()).equals(dates):
            raise ValueError("Every SKU needs the same contiguous daily dates")
    return df.sort_values(["sku", "date"]).reset_index(drop=True)
