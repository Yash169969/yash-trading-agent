"""
Educational backtest scaffold.
Input CSV columns required: timestamp, open, high, low, close, volume.
This is intentionally a baseline, not a profitable strategy.
It uses a simple moving-average crossover as an example only.
Add point-in-time data, corporate-action adjustments, fees, spread, slippage,
market impact, realistic order fills, and out-of-sample validation before use.
"""
import pandas as pd
import numpy as np

CSV = "ohlcv.csv"
FAST = 20
SLOW = 50
FEE_BPS_PER_SIDE = 5.0
SLIPPAGE_BPS_PER_SIDE = 2.0

df = pd.read_csv(CSV, parse_dates=["timestamp"]).sort_values("timestamp")
required = {"timestamp","open","high","low","close","volume"}
missing = required - set(df.columns)
if missing:
    raise ValueError(f"Missing columns: {missing}")

df["fast"] = df["close"].rolling(FAST, min_periods=FAST).mean()
df["slow"] = df["close"].rolling(SLOW, min_periods=SLOW).mean()
# Signal known at bar close; position applied on NEXT bar open to avoid look-ahead.
df["signal_at_close"] = (df["fast"] > df["slow"]).astype(int)
df["position"] = df["signal_at_close"].shift(1).fillna(0)
df["asset_return"] = df["open"].pct_change().fillna(0)
df["turnover"] = df["position"].diff().abs().fillna(df["position"].abs())
cost_rate = (FEE_BPS_PER_SIDE + SLIPPAGE_BPS_PER_SIDE) / 10000
df["strategy_return"] = df["position"] * df["asset_return"] - df["turnover"] * cost_rate
df["equity_curve"] = (1 + df["strategy_return"]).cumprod()
df["drawdown"] = df["equity_curve"] / df["equity_curve"].cummax() - 1

r = df["strategy_return"].dropna()
wins = r[r > 0]
losses = r[r < 0]
print("Bars:", len(df))
print("Total return:", df["equity_curve"].iloc[-1] - 1)
print("Max drawdown:", df["drawdown"].min())
print("Win bar fraction:", (r > 0).mean())
print("Profit factor (bar-level, not trade-level):",
      wins.sum() / abs(losses.sum()) if len(losses) else np.nan)

# Required next steps:
# 1. Use a trade-level engine with stops/targets and realistic intrabar sequencing.
# 2. Include brokerage, exchange charges, taxes, spread and slippage for the product.
# 3. Split chronologically into train/validation/test; never randomly shuffle time series.
# 4. Test multiple regimes and symbols; account for survivorship bias.
# 5. Bootstrap trade outcomes and report uncertainty, not only a single equity curve.
