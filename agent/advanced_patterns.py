"""Comprehensive candlestick, chart-pattern, market-structure, and SMC/liquidity detector.

All SMC/liquidity detectors explicitly label observable OHLCV behaviour as structural
hypotheses—an OHLCV chart cannot prove actual institutional orders or hidden stops.
"""
from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from .technical_library import validate_ohlcv_df, atr as calc_atr


def _candle_geom(row: pd.Series) -> dict[str, float | bool]:
    o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
    rng = max(h - l, 1e-9)
    body = abs(c - o)
    upper = h - max(o, c)
    lower = min(o, c) - l
    return {
        "open": o,
        "high": h,
        "low": l,
        "close": c,
        "range": rng,
        "body": body,
        "upper": upper,
        "lower": lower,
        "body_ratio": body / rng,
        "upper_ratio": upper / rng,
        "lower_ratio": lower / rng,
        "bullish": c > o,
        "bearish": c < o,
    }


def _prior_trend(df: pd.DataFrame, idx: int, lookback: int = 8) -> str:
    start = max(0, idx - lookback)
    if idx - start < 3:
        return "unknown"
    first = float(df["close"].iloc[start])
    last = float(df["close"].iloc[idx - 1])
    pct = (last - first) / max(first, 1e-9)
    if pct > 0.004:
        return "uptrend"
    if pct < -0.004:
        return "downtrend"
    return "sideways"


def detect_all_candlesticks(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Detect single-, two-, and three-candle patterns with full geometry & evidence."""
    x = validate_ohlcv_df(df, min_bars=3)
    avg_rng = (x["high"] - x["low"]).rolling(14, min_periods=1).mean()
    hits: list[dict[str, Any]] = []

    def add(i: int, name: str, direction: str, group: str, confidence: float, evidence: str, invalidation: float) -> None:
        hits.append(
            {
                "index": int(i),
                "timestamp": str(x.index[i]),
                "pattern": name,
                "group": group,
                "direction": direction,
                "prior_trend": _prior_trend(x, i),
                "confidence": round(confidence, 2),
                "evidence": evidence,
                "invalidation_level": round(float(invalidation), 4),
            }
        )

    for i in range(len(x)):
        c = _candle_geom(x.iloc[i])
        ar = max(float(avg_rng.iloc[i]), 1e-9)
        ts_trend = _prior_trend(x, i)

        # --- Single-candle patterns ---
        if c["body_ratio"] <= 0.10:
            if c["lower_ratio"] >= 0.65 and c["upper_ratio"] <= 0.15:
                add(i, "dragonfly_doji", "bullish", "single", 0.65, f"body_ratio={c['body_ratio']:.2f}, lower={c['lower_ratio']:.2f}", c["low"])
            elif c["upper_ratio"] >= 0.65 and c["lower_ratio"] <= 0.15:
                add(i, "gravestone_doji", "bearish", "single", 0.65, f"body_ratio={c['body_ratio']:.2f}, upper={c['upper_ratio']:.2f}", c["high"])
            elif c["lower_ratio"] >= 0.35 and c["upper_ratio"] >= 0.35:
                add(i, "long_legged_doji", "neutral", "single", 0.55, f"body_ratio={c['body_ratio']:.2f}, balanced long wicks", c["low"])
            else:
                add(i, "doji", "neutral", "single", 0.50, f"body_ratio={c['body_ratio']:.2f}", c["low"])

        if c["lower"] >= 2.0 * max(c["body"], 1e-9) and c["upper_ratio"] <= 0.18 and c["body_ratio"] > 0.10:
            if ts_trend == "uptrend":
                add(i, "hanging_man", "bearish", "single", 0.60, "Long lower wick after uptrend", c["high"])
            else:
                add(i, "hammer", "bullish", "single", 0.65, "Long lower wick, small upper wick", c["low"])

        if c["upper"] >= 2.0 * max(c["body"], 1e-9) and c["lower_ratio"] <= 0.18 and c["body_ratio"] > 0.10:
            if ts_trend == "downtrend":
                add(i, "inverted_hammer", "bullish", "single", 0.60, "Long upper wick after downtrend", c["low"])
            else:
                add(i, "shooting_star", "bearish", "single", 0.65, "Long upper wick, small lower wick", c["high"])

        if c["body_ratio"] >= 0.85:
            if c["bullish"]:
                add(i, "bullish_marubozu", "bullish", "single", 0.72, f"body_ratio={c['body_ratio']:.2f}", c["low"])
            elif c["bearish"]:
                add(i, "bearish_marubozu", "bearish", "single", 0.72, f"body_ratio={c['body_ratio']:.2f}", c["high"])

        if 0.10 < c["body_ratio"] <= 0.30 and c["upper_ratio"] >= 0.25 and c["lower_ratio"] >= 0.25:
            if c["range"] >= 1.3 * ar:
                add(i, "high_wave_candle", "neutral", "single", 0.50, "Wide range with small central body", c["low"])
            else:
                add(i, "spinning_top", "neutral", "single", 0.48, "Small body with symmetric wicks", c["low"])

        if c["upper_ratio"] >= 0.60 and c["body_ratio"] > 0.10:
            add(i, "long_upper_wick", "bearish", "single", 0.52, f"upper_ratio={c['upper_ratio']:.2f}", c["high"])
        if c["lower_ratio"] >= 0.60 and c["body_ratio"] > 0.10:
            add(i, "long_lower_wick", "bullish", "single", 0.52, f"lower_ratio={c['lower_ratio']:.2f}", c["low"])

        # --- Two-candle patterns ---
        if i >= 1:
            p = _candle_geom(x.iloc[i - 1])
            if p["bearish"] and c["bullish"] and c["open"] <= p["close"] and c["close"] >= p["open"]:
                add(i, "bullish_engulfing", "bullish", "two_candle", 0.74, "Bullish body engulfs prior bearish body", min(c["low"], p["low"]))
            if p["bullish"] and c["bearish"] and c["open"] >= p["close"] and c["close"] <= p["open"]:
                add(i, "bearish_engulfing", "bearish", "two_candle", 0.74, "Bearish body engulfs prior bullish body", max(c["high"], p["high"]))
            if p["bearish"] and c["bullish"] and c["open"] > p["close"] and c["close"] < p["open"]:
                add(i, "bullish_harami", "bullish", "two_candle", 0.58, "Bullish body contained inside prior bearish body", p["low"])
            if p["bullish"] and c["bearish"] and c["open"] < p["close"] and c["close"] > p["open"]:
                add(i, "bearish_harami", "bearish", "two_candle", 0.58, "Bearish body contained inside prior bullish body", p["high"])
            mid_p = (p["open"] + p["close"]) / 2.0
            if p["bearish"] and c["bullish"] and c["open"] < p["close"] and c["close"] > mid_p and c["close"] < p["open"]:
                add(i, "piercing_line", "bullish", "two_candle", 0.66, "Bullish close penetrates >50% of prior bearish body", min(c["low"], p["low"]))
            if p["bullish"] and c["bearish"] and c["open"] > p["close"] and c["close"] < mid_p and c["close"] > p["open"]:
                add(i, "dark_cloud_cover", "bearish", "two_candle", 0.66, "Bearish close penetrates >50% of prior bullish body", max(c["high"], p["high"]))
            tol = 0.0015 * max(c["close"], 1e-9)
            if abs(c["high"] - p["high"]) <= tol and p["bullish"] and c["bearish"]:
                add(i, "tweezer_top", "bearish", "two_candle", 0.62, "Matching swing highs with bearish rejection", max(c["high"], p["high"]))
            if abs(c["low"] - p["low"]) <= tol and p["bearish"] and c["bullish"]:
                add(i, "tweezer_bottom", "bullish", "two_candle", 0.62, "Matching swing lows with bullish rejection", min(c["low"], p["low"]))
            if p["bearish"] and c["bullish"] and c["open"] >= p["open"] and c["body_ratio"] >= 0.7:
                add(i, "bullish_kicker", "bullish", "two_candle", 0.78, "Sharp bullish gap-open reversal", c["low"])
            if p["bullish"] and c["bearish"] and c["open"] <= p["open"] and c["body_ratio"] >= 0.7:
                add(i, "bearish_kicker", "bearish", "two_candle", 0.78, "Sharp bearish gap-open reversal", c["high"])
            if c["high"] <= p["high"] and c["low"] >= p["low"]:
                add(i, "inside_bar", "neutral", "two_candle", 0.55, "Candle range fully inside prior candle", p["low"])
            if c["high"] > p["high"] and c["low"] < p["low"]:
                add(i, "outside_bar", "bullish" if c["bullish"] else "bearish", "two_candle", 0.60, "Candle range engulfs prior candle range", c["low"] if c["bullish"] else c["high"])

        # --- Three-candle patterns ---
        if i >= 2:
            p2 = _candle_geom(x.iloc[i - 2])
            p1 = _candle_geom(x.iloc[i - 1])
            mid2 = (p2["open"] + p2["close"]) / 2.0

            if p2["bearish"] and p1["body_ratio"] <= 0.35 and c["bullish"] and c["close"] > mid2:
                name = "morning_doji_star" if p1["body_ratio"] <= 0.10 else "morning_star"
                add(i, name, "bullish", "three_candle", 0.76, "Bearish bar -> small indecision -> bullish reclaim >50%", min(p2["low"], p1["low"], c["low"]))
            if p2["bullish"] and p1["body_ratio"] <= 0.35 and c["bearish"] and c["close"] < mid2:
                name = "evening_doji_star" if p1["body_ratio"] <= 0.10 else "evening_star"
                add(i, name, "bearish", "three_candle", 0.76, "Bullish bar -> small indecision -> bearish close <50%", max(p2["high"], p1["high"], c["high"]))
            if (
                p2["bullish"] and p1["bullish"] and c["bullish"]
                and p1["close"] > p2["close"] and c["close"] > p1["close"]
                and p2["body_ratio"] >= 0.5 and p1["body_ratio"] >= 0.5 and c["body_ratio"] >= 0.5
            ):
                add(i, "three_white_soldiers", "bullish", "three_candle", 0.78, "Three consecutive strong bullish closes", p2["low"])
            if (
                p2["bearish"] and p1["bearish"] and c["bearish"]
                and p1["close"] < p2["close"] and c["close"] < p1["close"]
                and p2["body_ratio"] >= 0.5 and p1["body_ratio"] >= 0.5 and c["body_ratio"] >= 0.5
            ):
                add(i, "three_black_crows", "bearish", "three_candle", 0.78, "Three consecutive strong bearish closes", p2["high"])
            if p2["bearish"] and p1["bullish"] and p1["open"] > p2["close"] and p1["close"] < p2["open"] and c["bullish"] and c["close"] > p2["open"]:
                add(i, "three_inside_up", "bullish", "three_candle", 0.72, "Bullish harami confirmed by third bullish close", p2["low"])
            if p2["bullish"] and p1["bearish"] and p1["open"] < p2["close"] and p1["close"] > p2["open"] and c["bearish"] and c["close"] < p2["open"]:
                add(i, "three_inside_down", "bearish", "three_candle", 0.72, "Bearish harami confirmed by third bearish close", p2["high"])
            if p2["bearish"] and p1["bullish"] and p1["open"] <= p2["close"] and p1["close"] >= p2["open"] and c["bullish"] and c["close"] > p1["close"]:
                add(i, "three_outside_up", "bullish", "three_candle", 0.74, "Bullish engulfing confirmed by follow-through", p2["low"])
            if p2["bullish"] and p1["bearish"] and p1["open"] >= p2["close"] and p1["close"] <= p2["open"] and c["bearish"] and c["close"] < p1["close"]:
                add(i, "three_outside_down", "bearish", "three_candle", 0.74, "Bearish engulfing confirmed by follow-through", p2["high"])
            if (
                i >= 3
                and _candle_geom(x.iloc[i - 3])["bullish"]
                and p2["bullish"] and p1["bullish"]
                and c["bearish"] and c["open"] >= p1["close"] and c["close"] <= _candle_geom(x.iloc[i - 3])["open"]
            ):
                add(i, "three_line_strike_bearish", "bearish", "three_candle", 0.68, "Three bullish bars engulfed by reversal bar", c["high"])
            if (
                i >= 3
                and _candle_geom(x.iloc[i - 3])["bearish"]
                and p2["bearish"] and p1["bearish"]
                and c["bullish"] and c["open"] <= p1["close"] and c["close"] >= _candle_geom(x.iloc[i - 3])["open"]
            ):
                add(i, "three_line_strike_bullish", "bullish", "three_candle", 0.68, "Three bearish bars engulfed by reversal bar", c["low"])

    return hits


def analyze_market_structure(df: pd.DataFrame, window: int = 3) -> dict[str, Any]:
    """Identify HH/HL/LH/LL swings, trend bias, BOS, CHoCH, S/R, and supply/demand zones."""
    x = validate_ohlcv_df(df, min_bars=max(10, window * 2 + 2))
    highs, lows = [], []
    for i in range(window, len(x) - window):
        if x["high"].iloc[i] == x["high"].iloc[i - window : i + window + 1].max():
            highs.append({"index": i, "timestamp": str(x.index[i]), "price": round(float(x["high"].iloc[i]), 4)})
        if x["low"].iloc[i] == x["low"].iloc[i - window : i + window + 1].min():
            lows.append({"index": i, "timestamp": str(x.index[i]), "price": round(float(x["low"].iloc[i]), 4)})

    labels = []
    if len(highs) >= 2:
        labels.append("HH" if highs[-1]["price"] > highs[-2]["price"] else "LH")
    if len(lows) >= 2:
        labels.append("HL" if lows[-1]["price"] > lows[-2]["price"] else "LL")

    last_close = float(x["close"].iloc[-1])
    prev_close = float(x["close"].iloc[-2])

    bos_up = bool(highs and prev_close <= highs[-1]["price"] < last_close)
    bos_down = bool(lows and prev_close >= lows[-1]["price"] > last_close)

    if "HH" in labels and "HL" in labels:
        trend = "uptrend"
    elif "LH" in labels and "LL" in labels:
        trend = "downtrend"
    else:
        trend = "range"

    choch_bull = bool(trend == "downtrend" and highs and last_close > highs[-1]["price"])
    choch_bear = bool(trend == "uptrend" and lows and last_close < lows[-1]["price"])

    support = lows[-1]["price"] if lows else round(float(x["low"].tail(20).min()), 4)
    resistance = highs[-1]["price"] if highs else round(float(x["high"].tail(20).max()), 4)

    return {
        "trend": trend,
        "structure_labels": labels,
        "swing_highs": highs[-6:],
        "swing_lows": lows[-6:],
        "support": support,
        "resistance": resistance,
        "bos_bullish": bos_up,
        "bos_bearish": bos_down,
        "choch_bullish": choch_bull,
        "choch_bearish": choch_bear,
        "choch_note": "CHoCH is a context shift only; require structural confirmation and R:R before entry.",
    }


def detect_liquidity_and_smc(df: pd.DataFrame, eq_tol_pct: float = 0.002) -> dict[str, Any]:
    """Detect objective OHLCV liquidity sweeps, equal highs/lows, FVGs, and OB candidates."""
    x = validate_ohlcv_df(df, min_bars=15)
    ms = analyze_market_structure(x, window=2)
    highs = ms["swing_highs"]
    lows = ms["swing_lows"]

    equal_highs, equal_lows = [], []
    for i in range(1, len(highs)):
        a, b = highs[i - 1], highs[i]
        if abs(b["price"] - a["price"]) / max(a["price"], 1e-9) <= eq_tol_pct:
            equal_highs.append({"level": round((a["price"] + b["price"]) / 2.0, 4), "type": "buy_side_liquidity_candidate"})
    for i in range(1, len(lows)):
        a, b = lows[i - 1], lows[i]
        if abs(b["price"] - a["price"]) / max(a["price"], 1e-9) <= eq_tol_pct:
            equal_lows.append({"level": round((a["price"] + b["price"]) / 2.0, 4), "type": "sell_side_liquidity_candidate"})

    # Fair Value Gaps (3-candle imbalances)
    fvgs = []
    for i in range(2, len(x)):
        h0 = float(x["high"].iloc[i - 2])
        l0 = float(x["low"].iloc[i - 2])
        h2 = float(x["high"].iloc[i])
        l2 = float(x["low"].iloc[i])
        if l2 > h0:
            mitigated = bool((x["low"].iloc[i + 1 :] <= h0).any()) if i + 1 < len(x) else False
            fvgs.append({"index": i, "timestamp": str(x.index[i]), "direction": "bullish", "low": round(h0, 4), "high": round(l2, 4), "mitigated": mitigated})
        elif h2 < l0:
            mitigated = bool((x["high"].iloc[i + 1 :] >= l0).any()) if i + 1 < len(x) else False
            fvgs.append({"index": i, "timestamp": str(x.index[i]), "direction": "bearish", "low": round(h2, 4), "high": round(l0, 4), "mitigated": mitigated})

    # Liquidity sweeps on latest bar vs prior 20-bar range
    prior = x.iloc[-21:-1] if len(x) >= 21 else x.iloc[:-1]
    prev_high = float(prior["high"].max())
    prev_low = float(prior["low"].min())
    last = x.iloc[-1]
    bull_sweep = bool(float(last["low"]) < prev_low and float(last["close"]) > prev_low)
    bear_sweep = bool(float(last["high"]) > prev_high and float(last["close"]) < prev_high)

    # Order-block candidates (last opposing candle before a strong impulse > 1.5 ATR)
    a_series = calc_atr(x, 14)
    obs = []
    for i in range(1, len(x)):
        if pd.isna(a_series.iloc[i]):
            continue
        body = abs(float(x["close"].iloc[i]) - float(x["open"].iloc[i]))
        if body > 1.5 * float(a_series.iloc[i]):
            prev_bar = x.iloc[i - 1]
            if float(x["close"].iloc[i]) > float(x["open"].iloc[i]) and float(prev_bar["close"]) < float(prev_bar["open"]):
                obs.append({"index": i - 1, "direction": "bullish_ob_candidate", "low": round(float(prev_bar["low"]), 4), "high": round(float(prev_bar["high"]), 4)})
            elif float(x["close"].iloc[i]) < float(x["open"].iloc[i]) and float(prev_bar["close"]) > float(prev_bar["open"]):
                obs.append({"index": i - 1, "direction": "bearish_ob_candidate", "low": round(float(prev_bar["low"]), 4), "high": round(float(prev_bar["high"]), 4)})

    return {
        "equal_highs": equal_highs,
        "equal_lows": equal_lows,
        "bullish_liquidity_sweep": bull_sweep,
        "bearish_liquidity_sweep": bear_sweep,
        "failed_breakout_trap": bear_sweep,
        "failed_breakdown_trap": bull_sweep,
        "fair_value_gaps": fvgs[-10:],
        "order_block_candidates": obs[-6:],
        "disclaimer": "OHLCV-derived structural hypotheses only; does not reveal actual institutional order books or stops.",
    }


def detect_chart_patterns(df: pd.DataFrame, tol_pct: float = 0.006) -> list[dict[str, Any]]:
    """Detect geometric chart patterns with measured-move targets and invalidations."""
    x = validate_ohlcv_df(df, min_bars=25)
    ms = analyze_market_structure(x, window=2)
    highs = ms["swing_highs"]
    lows = ms["swing_lows"]
    patterns: list[dict[str, Any]] = []
    last_close = float(x["close"].iloc[-1])
    vol_recent = float(x["volume"].iloc[-1])
    vol_avg = float(x["volume"].iloc[-21:-1].mean()) if len(x) >= 21 else float(x["volume"].mean())
    vol_ok = vol_recent >= 1.2 * max(vol_avg, 1e-9)

    def add(name: str, direction: str, target: float, invalidation: float, conf: float, evidence: str) -> None:
        patterns.append(
            {
                "pattern": name,
                "direction": direction,
                "timestamp": str(x.index[-1]),
                "entry_reference": round(last_close, 4),
                "measured_target": round(float(target), 4),
                "invalidation_level": round(float(invalidation), 4),
                "volume_confirmed": vol_ok,
                "confidence": round(conf, 2),
                "evidence": evidence,
            }
        )

    # Double Top / Double Bottom
    if len(highs) >= 2:
        h1, h2 = highs[-2]["price"], highs[-1]["price"]
        if abs(h1 - h2) / max(h1, 1e-9) <= tol_pct:
            neckline = float(x["low"].iloc[highs[-2]["index"] : highs[-1]["index"] + 1].min())
            height = max(h1, h2) - neckline
            add("double_top", "bearish", neckline - height, max(h1, h2), 0.68 if last_close < neckline else 0.52, f"Two peaks ~{h1:.2f}/{h2:.2f}, neckline={neckline:.2f}")

    if len(lows) >= 2:
        l1, l2 = lows[-2]["price"], lows[-1]["price"]
        if abs(l1 - l2) / max(l1, 1e-9) <= tol_pct:
            neckline = float(x["high"].iloc[lows[-2]["index"] : lows[-1]["index"] + 1].max())
            height = neckline - min(l1, l2)
            add("double_bottom", "bullish", neckline + height, min(l1, l2), 0.68 if last_close > neckline else 0.52, f"Two troughs ~{l1:.2f}/{l2:.2f}, neckline={neckline:.2f}")

    # Triple Top / Triple Bottom
    if len(highs) >= 3:
        vals = [highs[-3]["price"], highs[-2]["price"], highs[-1]["price"]]
        if (max(vals) - min(vals)) / max(np.mean(vals), 1e-9) <= tol_pct:
            neck = float(x["low"].iloc[highs[-3]["index"] : highs[-1]["index"] + 1].min())
            add("triple_top", "bearish", neck - (max(vals) - neck), max(vals), 0.64, f"Three aligned highs around {np.mean(vals):.2f}")

    if len(lows) >= 3:
        vals = [lows[-3]["price"], lows[-2]["price"], lows[-1]["price"]]
        if (max(vals) - min(vals)) / max(np.mean(vals), 1e-9) <= tol_pct:
            neck = float(x["high"].iloc[lows[-3]["index"] : lows[-1]["index"] + 1].max())
            add("triple_bottom", "bullish", neck + (neck - min(vals)), min(vals), 0.64, f"Three aligned lows around {np.mean(vals):.2f}")

    # Head & Shoulders / Inverse H&S
    if len(highs) >= 3:
        ls, hd, rs = highs[-3]["price"], highs[-2]["price"], highs[-1]["price"]
        if hd > ls and hd > rs and abs(ls - rs) / max(hd, 1e-9) <= tol_pct * 2:
            neck = float(x["low"].iloc[highs[-3]["index"] : highs[-1]["index"] + 1].min())
            add("head_and_shoulders", "bearish", neck - (hd - neck), hd, 0.66, f"LS={ls:.2f}, H={hd:.2f}, RS={rs:.2f}")

    if len(lows) >= 3:
        ls, hd, rs = lows[-3]["price"], lows[-2]["price"], lows[-1]["price"]
        if hd < ls and hd < rs and abs(ls - rs) / max(abs(hd), 1e-9) <= tol_pct * 2:
            neck = float(x["high"].iloc[lows[-3]["index"] : lows[-1]["index"] + 1].max())
            add("inverse_head_and_shoulders", "bullish", neck + (neck - hd), hd, 0.66, f"LS={ls:.2f}, H={hd:.2f}, RS={rs:.2f}")

    # Triangles, Wedges, Rectangle (based on recent swing slopes)
    if len(highs) >= 2 and len(lows) >= 2:
        dh = (highs[-1]["price"] - highs[-2]["price"]) / max(highs[-2]["price"], 1e-9)
        dl = (lows[-1]["price"] - lows[-2]["price"]) / max(lows[-2]["price"], 1e-9)
        height = max(highs[-1]["price"], highs[-2]["price"]) - min(lows[-1]["price"], lows[-2]["price"])
        if abs(dh) <= tol_pct and dl > tol_pct:
            add("ascending_triangle", "bullish", highs[-1]["price"] + height, lows[-1]["price"], 0.65, "Flat resistance with rising higher lows")
        elif dh < -tol_pct and abs(dl) <= tol_pct:
            add("descending_triangle", "bearish", lows[-1]["price"] - height, highs[-1]["price"], 0.65, "Flat support with lower highs")
        elif dh < -tol_pct and dl > tol_pct:
            add("symmetrical_triangle", "neutral", last_close + height if last_close > highs[-1]["price"] else last_close - height, lows[-1]["price"], 0.60, "Converging highs and lows")
        elif abs(dh) <= tol_pct and abs(dl) <= tol_pct:
            add("rectangle", "neutral", highs[-1]["price"] + height if last_close > highs[-1]["price"] else lows[-1]["price"] - height, lows[-1]["price"], 0.58, "Horizontal range channel")
        elif dh > 0 and dl > 0 and dl > dh:
            add("rising_wedge", "bearish", lows[-2]["price"], highs[-1]["price"], 0.60, "Both boundaries rising with converging slope")
        elif dh < 0 and dl < 0 and dh < dl:
            add("falling_wedge", "bullish", highs[-2]["price"], lows[-1]["price"], 0.60, "Both boundaries falling with converging slope")

    # Bull/Bear Flag & Pennant (sharp pole followed by tight consolidation)
    if len(x) >= 20:
        pole = x.iloc[-20:-8]
        flag = x.iloc[-8:]
        pole_ret = (float(pole["close"].iloc[-1]) - float(pole["close"].iloc[0])) / max(float(pole["close"].iloc[0]), 1e-9)
        flag_range = float(flag["high"].max() - flag["low"].min())
        pole_range = max(float(pole["high"].max() - pole["low"].min()), 1e-9)
        if pole_ret >= 0.02 and flag_range <= 0.5 * pole_range:
            add("bull_flag", "bullish", float(flag["high"].max()) + pole_range, float(flag["low"].min()), 0.66, "Upward pole followed by tight consolidation")
        elif pole_ret <= -0.02 and flag_range <= 0.5 * pole_range:
            add("bear_flag", "bearish", float(flag["low"].min()) - pole_range, float(flag["high"].max()), 0.66, "Downward pole followed by tight consolidation")

    return patterns
