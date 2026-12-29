"""Causal multi-timeframe OHLCV resampling and confluence alignment."""
from __future__ import annotations

from typing import Any
import pandas as pd

from .technical_library import validate_ohlcv_df, ema, rsi

TIMEFRAME_MAP = {
    "1m": "1min",
    "3m": "3min",
    "5m": "5min",
    "10m": "10min",
    "15m": "15min",
    "30m": "30min",
    "1h": "1h",
    "4h": "4h",
    "1d": "1D",
}


def resample_ohlcv(df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Resample completed OHLCV candles to a higher timeframe without look-ahead."""
    x = validate_ohlcv_df(df, min_bars=1)
    if timeframe not in TIMEFRAME_MAP:
        raise ValueError(f"Unsupported timeframe '{timeframe}'. Supported: {sorted(TIMEFRAME_MAP)}")
    if not isinstance(x.index, pd.DatetimeIndex):
        raise ValueError("DatetimeIndex is required for timeframe resampling")
    rule = TIMEFRAME_MAP[timeframe]
    agg = (
        x.resample(rule, label="right", closed="right")
        .agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
        .dropna()
    )
    return agg


def timeframe_bias(df: pd.DataFrame) -> dict[str, Any]:
    """Compute directional bias on a single timeframe using EMA stack and RSI."""
    if len(df) < 15:
        return {"bias": "insufficient_data", "bars": len(df), "rsi14": None}
    e9 = ema(df["close"], 9)
    e21 = ema(df["close"], min(21, len(df)))
    r = rsi(df["close"], 14)
    c = float(df["close"].iloc[-1])
    e9v = float(e9.iloc[-1]) if pd.notna(e9.iloc[-1]) else c
    e21v = float(e21.iloc[-1]) if pd.notna(e21.iloc[-1]) else c
    rv = float(r.iloc[-1]) if pd.notna(r.iloc[-1]) else 50.0
    if c > e9v > e21v and rv >= 50:
        bias = "bullish"
    elif c < e9v < e21v and rv <= 50:
        bias = "bearish"
    else:
        bias = "neutral"
    return {"bias": bias, "bars": len(df), "close": round(c, 4), "rsi14": round(rv, 2)}


def evaluate_multi_timeframe(
    base_df: pd.DataFrame, higher_timeframes: tuple[str, ...] = ("15m", "1h")
) -> dict[str, Any]:
    """Assess alignment across base and higher timeframes."""
    x = validate_ohlcv_df(base_df, min_bars=15)
    results: dict[str, dict[str, Any]] = {"base": timeframe_bias(x)}
    if isinstance(x.index, pd.DatetimeIndex):
        for tf in higher_timeframes:
            try:
                htf = resample_ohlcv(x, tf)
                results[tf] = timeframe_bias(htf)
            except Exception as exc:
                results[tf] = {"bias": "unavailable", "error": str(exc)}
    biases = [v["bias"] for v in results.values() if v.get("bias") in {"bullish", "bearish", "neutral"}]
    bull_count = biases.count("bullish")
    bear_count = biases.count("bearish")
    if biases and bull_count == len(biases):
        alignment = "aligned_bullish"
    elif biases and bear_count == len(biases):
        alignment = "aligned_bearish"
    elif bull_count > bear_count:
        alignment = "leaning_bullish"
    elif bear_count > bull_count:
        alignment = "leaning_bearish"
    else:
        alignment = "mixed"
    return {"alignment": alignment, "timeframes": results, "causal_resampling": True}
