"""Executable strategies & pattern rules grounded in all 10 unique uploaded video transcripts.

Every function implements paraphrased, mathematically defined rules extracted from the
uploaded transcripts (`knowledge/video_course/`) with strict PAPER_ONLY safeguards.
"""
from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from .technical_library import compute_all_indicators, validate_ohlcv_df
from .advanced_patterns import (
    detect_all_candlesticks,
    analyze_market_structure,
    detect_liquidity_and_smc,
)


def detect_cup_and_handle(df: pd.DataFrame, lookback: int = 40, tol_pct: float = 0.015) -> dict[str, Any] | None:
    """Detect Cup & Handle / Inverted Cup & Handle (VIDEO_01, VIDEO_09)."""
    x = validate_ohlcv_df(df, min_bars=lookback)
    seg = x.iloc[-lookback:]
    cup_part = seg.iloc[:-8]
    handle_part = seg.iloc[-8:]

    left_rim = float(cup_part["high"].iloc[:8].max())
    right_rim = float(cup_part["high"].iloc[-8:].max())
    cup_low = float(cup_part["low"].iloc[8:-8].min()) if len(cup_part) > 16 else float(cup_part["low"].min())
    cup_depth = max(left_rim, right_rim) - cup_low

    if (
        cup_depth > 0
        and abs(left_rim - right_rim) / max(left_rim, 1e-9) <= tol_pct
        and float(handle_part["low"].min()) >= cup_low + 0.5 * cup_depth
    ):
        rim = max(left_rim, right_rim)
        close = float(seg["close"].iloc[-1])
        return {
            "pattern": "cup_and_handle",
            "direction": "bullish",
            "source_videos": ["aVGrr2hMY5o", "L5ecDZE3BNQ"],
            "rim_level": round(rim, 4),
            "cup_low": round(cup_low, 4),
            "handle_low": round(float(handle_part["low"].min()), 4),
            "measured_target": round(rim + cup_depth, 4),
            "invalidation_level": round(float(handle_part["low"].min()), 4),
            "breakout_confirmed": bool(close > rim),
            "timestamp": str(seg.index[-1]),
        }

    # Inverted Cup & Handle
    left_base = float(cup_part["low"].iloc[:8].min())
    right_base = float(cup_part["low"].iloc[-8:].min())
    cup_high = float(cup_part["high"].iloc[8:-8].max()) if len(cup_part) > 16 else float(cup_part["high"].max())
    inv_depth = cup_high - min(left_base, right_base)
    if (
        inv_depth > 0
        and abs(left_base - right_base) / max(left_base, 1e-9) <= tol_pct
        and float(handle_part["high"].max()) <= cup_high - 0.5 * inv_depth
    ):
        rim = min(left_base, right_base)
        close = float(seg["close"].iloc[-1])
        return {
            "pattern": "inverted_cup_and_handle",
            "direction": "bearish",
            "source_videos": ["aVGrr2hMY5o", "L5ecDZE3BNQ"],
            "rim_level": round(rim, 4),
            "cup_high": round(cup_high, 4),
            "handle_high": round(float(handle_part["high"].max()), 4),
            "measured_target": round(rim - inv_depth, 4),
            "invalidation_level": round(float(handle_part["high"].max()), 4),
            "breakout_confirmed": bool(close < rim),
            "timestamp": str(seg.index[-1]),
        }
    return None


def detect_broadening_formation(df: pd.DataFrame, window: int = 3) -> dict[str, Any] | None:
    """Detect expanding/broadening triangle (VIDEO_01): higher highs + lower lows."""
    x = validate_ohlcv_df(df, min_bars=25)
    ms = analyze_market_structure(x, window=window)
    highs, lows = ms["swing_highs"], ms["swing_lows"]
    if len(highs) >= 2 and len(lows) >= 2:
        if highs[-1]["price"] > highs[-2]["price"] and lows[-1]["price"] < lows[-2]["price"]:
            return {
                "pattern": "broadening_formation",
                "direction": "neutral_high_volatility",
                "source_videos": ["aVGrr2hMY5o"],
                "upper_bound": highs[-1]["price"],
                "lower_bound": lows[-1]["price"],
                "warning": "Expanding volatility; false breakouts and overshooting are common.",
                "timestamp": str(x.index[-1]),
            }
    return None


def detect_channel(df: pd.DataFrame, lookback: int = 25) -> dict[str, Any] | None:
    """Detect rising or falling parallel price channel (VIDEO_01, VIDEO_09)."""
    x = validate_ohlcv_df(df, min_bars=lookback)
    seg = x.iloc[-lookback:]
    t = np.arange(len(seg), dtype=float)
    slope_h, _ = np.polyfit(t, seg["high"].values, 1)
    slope_l, _ = np.polyfit(t, seg["low"].values, 1)
    mean_p = max(float(seg["close"].mean()), 1e-9)
    sh_pct = slope_h / mean_p
    sl_pct = slope_l / mean_p

    if abs(sh_pct - sl_pct) <= 0.0015 and abs(sh_pct) >= 0.0005:
        direction = "rising_channel" if sh_pct > 0 else "falling_channel"
        return {
            "pattern": direction,
            "direction": "bullish" if sh_pct > 0 else "bearish",
            "source_videos": ["aVGrr2hMY5o", "L5ecDZE3BNQ"],
            "slope_high_pct": round(float(sh_pct * 100), 4),
            "slope_low_pct": round(float(sl_pct * 100), 4),
            "timestamp": str(seg.index[-1]),
        }
    return None


def evaluate_video_strategies(
    symbol: str,
    df: pd.DataFrame,
    allow_short: bool = False,
    min_rr: float = 2.0,
) -> dict[str, Any]:
    """Evaluate all transcript-grounded video rules and return structured PAPER_ONLY candidates."""
    x = compute_all_indicators(df)
    if len(x) < 30:
        return {"symbol": symbol, "candidates": [], "patterns_detected": [], "mode": "PAPER_ONLY"}

    r = x.iloc[-1]
    prev = x.iloc[-2]
    c = float(r["close"])
    atr_v = float(r["atr14"]) if pd.notna(r["atr14"]) and float(r["atr14"]) > 0 else max(c * 0.01, 0.05)
    rvol = float(r["rvol"]) if pd.notna(r["rvol"]) else 1.0
    ts = str(x.index[-1])

    ms = analyze_market_structure(x, window=3)
    smc = detect_liquidity_and_smc(x)
    candles = detect_all_candlesticks(x)
    recent_candles = [k for k in candles if k["index"] >= len(x) - 2]

    extra_patterns: list[dict[str, Any]] = []
    cup = detect_cup_and_handle(x)
    if cup:
        extra_patterns.append(cup)
    broad = detect_broadening_formation(x)
    if broad:
        extra_patterns.append(broad)
    chan = detect_channel(x)
    if chan:
        extra_patterns.append(chan)

    candidates: list[dict[str, Any]] = []

    def emit(name: str, side: str, stop: float, rr: float, conf: float, sources: list[str], reason: str, evidence: dict[str, Any]) -> None:
        if side == "SELL" and not allow_short:
            return
        if rr + 1e-9 < min_rr:
            return
        if side == "BUY":
            if stop >= c:
                stop = c - atr_v
            target = c + rr * (c - stop)
        else:
            if stop <= c:
                stop = c + atr_v
            target = c - rr * (stop - c)
        candidates.append(
            {
                "symbol": symbol,
                "strategy": name,
                "signal": side,
                "entry": round(c, 4),
                "stop_loss": round(stop, 4),
                "target": round(target, 4),
                "risk_reward": round(rr, 2),
                "confidence": round(conf, 2),
                "source_videos": sources,
                "reason": reason,
                "evidence": evidence,
                "timestamp": ts,
                "mode": "PAPER_ONLY",
            }
        )

    # Rule 1 (VIDEO_01): Two-mode breakout (A: volume-confirmed close, B: retest hold)
    prior_high = float(r["dc_upper"]) if pd.notna(r["dc_upper"]) else float(x["high"].iloc[-21:-1].max())
    if c > prior_high and float(prev["close"]) <= prior_high and rvol >= 1.2:
        emit(
            "video01_breakout_close_vol",
            "BUY",
            min(float(r["low"]), prior_high) - 0.1 * atr_v,
            2.0,
            0.73,
            ["aVGrr2hMY5o"],
            "Close breakout above resistance confirmed by above-average volume (anti-false-breakout filter).",
            {"resistance": prior_high, "rvol": round(rvol, 2)},
        )
    if abs(float(r["low"]) - prior_high) / max(c, 1e-9) <= 0.004 and c > prior_high and c > float(r["open"]):
        emit(
            "video01_breakout_retest_hold",
            "BUY",
            float(r["low"]) - 0.2 * atr_v,
            2.0,
            0.75,
            ["aVGrr2hMY5o", "gfGMtIoPJyY"],
            "Pullback/retest held broken resistance level with bullish confirmation candle.",
            {"retest_level": prior_high},
        )

    # Rule 2 (VIDEO_02 & VIDEO_07): Trap / Liquidity Sweep + Stop-Loss Hunt Reversal
    if smc["bullish_liquidity_sweep"] and rvol >= 1.1:
        emit(
            "video02_07_sellside_trap_reversal",
            "BUY",
            float(r["low"]) - 0.2 * atr_v,
            2.0,
            0.74,
            ["XHOxOGlaAKw", "7Rh15Nmkidc"],
            "Sell-side liquidity swept and reclaimed with volume confirmation.",
            {"rvol": round(rvol, 2)},
        )
    if smc["bearish_liquidity_sweep"] and rvol >= 1.1:
        emit(
            "video02_07_buyside_trap_reversal",
            "SELL",
            float(r["high"]) + 0.2 * atr_v,
            2.0,
            0.74,
            ["XHOxOGlaAKw", "7Rh15Nmkidc"],
            "Buy-side liquidity swept and rejected with volume confirmation.",
            {"rvol": round(rvol, 2)},
        )

    # Rule 3 (VIDEO_03, VIDEO_06, VIDEO_10): Core Candlestick Patterns at S/R Context
    core_bull = {"hammer", "bullish_engulfing", "morning_star", "piercing_line", "inverted_hammer"}
    core_bear = {"shooting_star", "bearish_engulfing", "evening_star", "dark_cloud_cover", "hanging_man"}
    near_sup = abs(float(r["low"]) - ms["support"]) / max(c, 1e-9) <= 0.008
    near_res = abs(float(r["high"]) - ms["resistance"]) / max(c, 1e-9) <= 0.008
    for ck in recent_candles:
        if ck["pattern"] in core_bull and near_sup:
            emit(
                "video03_06_10_sr_candlestick_long",
                "BUY",
                float(ck["invalidation_level"]),
                2.0,
                0.71,
                ["VX-JFo3w0AQ", "miaGZZusRnE", "EVlQgmirnCg"],
                f"{ck['pattern']} formed at structural support with 1:2 R:R.",
                ck,
            )
        elif ck["pattern"] in core_bear and near_res:
            emit(
                "video03_06_10_sr_candlestick_short",
                "SELL",
                float(ck["invalidation_level"]),
                2.0,
                0.71,
                ["VX-JFo3w0AQ", "miaGZZusRnE", "EVlQgmirnCg"],
                f"{ck['pattern']} formed at structural resistance with 1:2 R:R.",
                ck,
            )

    # Rule 4 (VIDEO_08): Fair Value Gap (FVG) 50% Midpoint (CE) Retest with 1:2 R:R
    for fvg in smc["fair_value_gaps"]:
        if fvg["mitigated"]:
            continue
        mid = (fvg["low"] + fvg["high"]) / 2.0
        if fvg["direction"] == "bullish" and fvg["low"] <= c <= mid * 1.003:
            emit(
                "video08_fvg_ce_midpoint_long",
                "BUY",
                fvg["low"] - 0.15 * atr_v,
                2.0,
                0.72,
                ["Z1m66Is8lJ4"],
                "Price retraced into unmitigated bullish FVG 50% midpoint with 1:2 R:R.",
                {**fvg, "ce_midpoint": round(mid, 4)},
            )
        elif fvg["direction"] == "bearish" and mid * 0.997 <= c <= fvg["high"]:
            emit(
                "video08_fvg_ce_midpoint_short",
                "SELL",
                fvg["high"] + 0.15 * atr_v,
                2.0,
                0.72,
                ["Z1m66Is8lJ4"],
                "Price retraced into unmitigated bearish FVG 50% midpoint with 1:2 R:R.",
                {**fvg, "ce_midpoint": round(mid, 4)},
            )

    # Rule 5 (VIDEO_01 & VIDEO_09): Cup & Handle Breakout
    if cup and cup["breakout_confirmed"]:
        if cup["direction"] == "bullish":
            emit("video01_09_cup_handle_long", "BUY", cup["invalidation_level"], 2.0, 0.72, cup["source_videos"], "Confirmed Cup & Handle breakout above rim.", cup)
        else:
            emit("video01_09_inv_cup_handle_short", "SELL", cup["invalidation_level"], 2.0, 0.72, cup["source_videos"], "Confirmed Inverted Cup & Handle breakdown below rim.", cup)

    return {
        "symbol": symbol,
        "timestamp": ts,
        "candidates": candidates,
        "extra_patterns": extra_patterns,
        "mode": "PAPER_ONLY",
    }
