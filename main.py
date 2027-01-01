import argparse
import json
from pathlib import Path
import pandas as pd
from data import simulate, validate
from model import evaluate, next_forecast
from report import render

def main():
    parser = argparse.ArgumentParser(description="Retail demand forecasting")
    parser.add_argument("--csv", type=Path, help="Optional date,sku,units,promo CSV")
    parser.add_argument("--out", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    df = validate(pd.read_csv(args.csv)) if args.csv else simulate()
    actual, summary = evaluate(df)
    summary.update({"dataset": "user-provided CSV" if args.csv else "simulated retail data",
                    "observations": len(df), "skus": df.sku.nunique()})
    future = next_forecast(df)
    args.out.mkdir(exist_ok=True, parents=True)
    actual.to_csv(args.out/"backtest.csv", index=False)
    future.to_csv(args.out/"future.csv", index=False)
    (args.out/"metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    render(actual, future, summary, args.out/"dashboard.html")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
