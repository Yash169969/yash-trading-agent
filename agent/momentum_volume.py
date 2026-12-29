"""Momentum and volume intelligence module using completed bars only."""
from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from .technical_library import validate_ohlcv_df, rsi, macd, vwap, relative_volume


def _swing_indices(series: pd.Series, window: int = 2) -> tuple[list[int], list[int]]:
    highs, lows = [], []
    vals = series.values
    for i in range(window, len(vals) - window):
        seg = vals[i - window : i + window + 1]
        if np.isnan(seg).any():
            continue
        if vals[i] == np.max(seg):
            highs.append(i)
        if vals[i] == np.min(seg):
            lows.append(i)
    return highs, lows


def detect_divergence(
    price: pd.Series, indicator: pd.Series, window: int = 2, lookback: int = 40
) -> list[dict[str, Any]]:
    """Detect regular bullish/bearish divergences between price and an oscillator."""
    sub_p = price.iloc[-lookback:]
    sub_i = indicator.iloc[-lookback:]
    highs, lows = _swing_indices(sub_p, window=window)
    findings: list[dict[str, Any]] = []

    if len(lows) >= 2:
        l1, l2 = lows[-2], lows[-1]
        if (
            pd.notna(sub_i.iloc[l1])
            and pd.notna(sub_i.iloc[l2])
            and sub_p.iloc[l2] < sub_p.iloc[l1]
            and sub_i.iloc[l2] > sub_i.iloc[l1]
        ):
            findings.append(
                {
                    "type": "bullish_divergence",
                    "timestamp": str(sub_p.index[l2]),
                    "price_prev": float(sub_p.iloc[l1]),
                    "price_curr": float(sub_p.iloc[l2]),
                    "ind_prev": float(sub_i.iloc[l1]),
                    "ind_curr": float(sub_i.iloc[l2]),
                }
            )
    if len(highs) >= 2:
        h1, h2 = highs[-2], highs[-1]
        if (
            pd.notna(sub_i.iloc[h1])
            and pd.notna(sub_i.iloc[h2])
            and sub_p.iloc[h2] > sub_p.iloc[h1]
            and sub_i.iloc[h2] < sub_i.iloc[h1]
        ):
            findings.append(
                {
                    "type": "bearish_divergence",
                    "timestamp": str(sub_p.index[h2]),
                    "price_prev": float(sub_p.iloc[h1]),
                    "price_curr": float(sub_p.iloc[h2]),
                    "ind_prev": float(sub_i.iloc[h1]),
                    "ind_curr": float(sub_i.iloc[h2]),
                }
            )
    return findings


def analyze_momentum_volume(df: pd.DataFrame) -> dict[str, Any]:
    """Return structured momentum, volume, VWAP, and divergence diagnostics."""
    x = validate_ohlcv_df(df, min_bars=20)
    r = rsi(x["close"], 14)
    m = macd(x["close"])
    v = vwap(x, session_grouped=True)
    rvol = relative_volume(x, 20)

    roc3 = x["close"].pct_change(3)
    roc_prev = roc3.shift(3)
    last_roc = float(roc3.iloc[-1]) if pd.notna(roc3.iloc[-1]) else 0.0
    prev_roc = float(roc_prev.iloc[-1]) if pd.notna(roc_prev.iloc[-1]) else 0.0

    last_rvol = float(rvol.iloc[-1]) if pd.notna(rvol.iloc[-1]) else None
    prev_close = float(x["close"].iloc[-2])
    curr_close = float(x["close"].iloc[-1])
    prev_vwap = float(v.iloc[-2]) if pd.notna(v.iloc[-2]) else None
    curr_vwap = float(v.iloc[-1]) if pd.notna(v.iloc[-1]) else None

    vwap_reclaim = bool(
        prev_vwap is not None and curr_vwap is not None and prev_close <= prev_vwap and curr_close > curr_vwap
    )
    vwap_rejection = bool(
        prev_vwap is not None
        and curr_vwap is not None
        and float(x["high"].iloc[-1]) >= curr_vwap
        and curr_close < curr_vwap
    )

    body = abs(curr_close - float(x["open"].iloc[-1]))
    span = max(float(x["high"].iloc[-1]) - float(x["low"].iloc[-1]), 1e-9)
    volume_climax = bool(last_rvol is not None and last_rvol >= 2.5 and body / span <= 0.45)
    volume_expansion = bool(last_rvol is not None and last_rvol >= 1.5)
    volume_contraction = bool(last_rvol is not None and last_rvol <= 0.7)

    rsi_div = detect_divergence(x["close"], r)
    macd_div = detect_divergence(x["close"], m["macd_hist"])

    return {
        "timestamp": str(x.index[-1]),
        "momentum_bias": "bullish" if last_roc > 0 else "bearish" if last_roc < 0 else "neutral",
        "momentum_accelerating": bool(abs(last_roc) > abs(prev_roc) and np.sign(last_roc) == np.sign(prev_roc)),
        "momentum_decelerating": bool(abs(last_roc) < abs(prev_roc)),
        "roc_3_pct": round(last_roc * 100.0, 3),
        "rsi14": round(float(r.iloc[-1]), 2) if pd.notna(r.iloc[-1]) else None,
        "macd_hist": round(float(m["macd_hist"].iloc[-1]), 4) if pd.notna(m["macd_hist"].iloc[-1]) else None,
        "relative_volume": round(last_rvol, 2) if last_rvol is not None else None,
        "volume_expansion": volume_expansion,
        "volume_contraction": volume_contraction,
        "volume_climax": volume_climax,
        "price_volume_confirmation": bool(volume_expansion and body / span >= 0.55),
        "vwap": round(curr_vwap, 4) if curr_vwap is not None else None,
        "above_vwap": bool(curr_vwap is not None and curr_close > curr_vwap),
        "vwap_reclaim": vwap_reclaim,
        "vwap_rejection": vwap_rejection,
        "rsi_divergences": rsi_div,
        "macd_divergences": macd_div,
        "completed_bars_only": True,
    }
