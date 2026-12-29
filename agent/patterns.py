from __future__ import annotations
from typing import Any
import pandas as pd

REQUIRED = {"open", "high", "low", "close", "volume"}

def validate_ohlcv(df: pd.DataFrame) -> None:
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("OHLCV data is empty")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid candle: high is below another OHLC value")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Invalid candle: low is above another OHLC value")
    if (df["volume"] < 0).any():
        raise ValueError("Volume cannot be negative")

def detect_candles(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Detect a small, explicit set of basic candle patterns; not a prediction."""
    validate_ohlcv(df)
    out = []
    for i in range(1, len(df)):
        r, prev = df.iloc[i], df.iloc[i - 1]
        body = abs(float(r.close) - float(r.open))
        span = max(float(r.high) - float(r.low), 1e-9)
        lower = min(float(r.open), float(r.close)) - float(r.low)
        upper = float(r.high) - max(float(r.open), float(r.close))
        name = None
        if body / span <= 0.10:
            name = "doji"
        elif lower >= 2 * max(body, 1e-9) and upper <= body:
            name = "hammer"
        elif upper >= 2 * max(body, 1e-9) and lower <= body:
            name = "shooting_star"
        elif (r.close > r.open and prev.close < prev.open and
              r.open <= prev.close and r.close >= prev.open):
            name = "bullish_engulfing"
        elif (r.close < r.open and prev.close > prev.open and
              r.open >= prev.close and r.close <= prev.open):
            name = "bearish_engulfing"
        if name:
            out.append({"index": int(i), "timestamp": str(df.index[i]), "pattern": name})
    return out

def detect_structure(df: pd.DataFrame, window: int = 3) -> dict[str, Any]:
    """Simple rolling swing structure; educational heuristic, not SMC certainty."""
    validate_ohlcv(df)
    if len(df) < window * 2 + 1:
        return {"bias": "insufficient_data", "swing_highs": [], "swing_lows": []}
    highs, lows = [], []
    for i in range(window, len(df) - window):
        if df.high.iloc[i] == df.high.iloc[i-window:i+window+1].max():
            highs.append({"index": i, "price": float(df.high.iloc[i])})
        if df.low.iloc[i] == df.low.iloc[i-window:i+window+1].min():
            lows.append({"index": i, "price": float(df.low.iloc[i])})
    bias = "range"
    if len(highs) >= 2 and len(lows) >= 2:
        up = highs[-1]["price"] > highs[-2]["price"] and lows[-1]["price"] > lows[-2]["price"]
        down = highs[-1]["price"] < highs[-2]["price"] and lows[-1]["price"] < lows[-2]["price"]
        bias = "uptrend" if up else "downtrend" if down else "range"
    return {"bias": bias, "swing_highs": highs, "swing_lows": lows}
