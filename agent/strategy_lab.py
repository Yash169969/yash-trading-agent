"""Executable 40-strategy lab connected to indicators, patterns, structure, SMC, and MTF."""
from __future__ import annotations

from typing import Any
import pandas as pd

from .technical_library import compute_all_indicators, opening_range
from .advanced_patterns import (
    detect_all_candlesticks,
    detect_chart_patterns,
    analyze_market_structure,
    detect_liquidity_and_smc,
)
from .momentum_volume import analyze_momentum_volume
from .multi_timeframe import evaluate_multi_timeframe
from .strategy_playbook import STRATEGY_PLAYBOOK


def _candidate(
    strategy: str,
    side: str,
    entry: float,
    stop: float,
    target: float,
    confidence: float,
    reason: str,
    evidence: dict[str, Any] | None = None,
    timestamp: str = "",
) -> dict[str, Any] | None:
    if side not in ("BUY", "SELL") or entry <= 0:
        return None
    if side == "BUY" and not (stop < entry < target):
        return None
    if side == "SELL" and not (target < entry < stop):
        return None
    risk = abs(entry - stop)
    reward = abs(target - entry)
    if risk <= 0:
        return None
    meta = STRATEGY_PLAYBOOK.get(strategy, {})
    return {
        "strategy": strategy,
        "signal": side,
        "entry": round(float(entry), 4),
        "stop_loss": round(float(stop), 4),
        "target": round(float(target), 4),
        "risk_reward": round(reward / risk, 2),
        "confidence": round(min(max(confidence, 0.0), 1.0), 2),
        "regime_required": meta.get("regime", "any"),
        "group": meta.get("group", "general"),
        "reason": reason,
        "evidence": evidence or {},
        "timestamp": timestamp,
        "invalidation_level": round(float(stop), 4),
        "mode": "PAPER_ONLY",
    }


def evaluate_all_strategies(
    symbol: str,
    df: pd.DataFrame,
    allow_short: bool = False,
    min_rr: float = 2.0,
) -> dict[str, Any]:
    """Run all 40 executable strategy evaluators on validated OHLCV data."""
    x = compute_all_indicators(df)
    if len(x) < 25:
        return {
            "symbol": symbol,
            "candidates": [],
            "rejected_no_trade": ["Insufficient bars (<25) for strategy lab evaluation."],
            "strategies_evaluated": len(STRATEGY_PLAYBOOK),
            "decision": "NO_TRADE",
            "mode": "PAPER_ONLY",
        }

    r = x.iloc[-1]
    prev = x.iloc[-2]
    ts = str(x.index[-1])
    c = float(r["close"])
    atr_v = float(r["atr14"]) if pd.notna(r["atr14"]) and float(r["atr14"]) > 0 else max(c * 0.01, 0.05)
    rvol = float(r["rvol"]) if pd.notna(r["rvol"]) else 1.0
    rsi_v = float(r["rsi14"]) if pd.notna(r["rsi14"]) else 50.0
    vwap_v = float(r["vwap"]) if pd.notna(r["vwap"]) else c
    ema9 = float(r["ema9"]) if pd.notna(r["ema9"]) else c
    ema21 = float(r["ema21"]) if pd.notna(r["ema21"]) else c
    ema50 = float(r["ema50"]) if pd.notna(r["ema50"]) else c

    orb = opening_range(x, bars=3)
    candles = detect_all_candlesticks(x)
    recent_candles = [k for k in candles if k["index"] >= len(x) - 2]
    chart_pats = detect_chart_patterns(x)
    pat_map = {p["pattern"]: p for p in chart_pats}
    ms = analyze_market_structure(x, window=3)
    smc = detect_liquidity_and_smc(x)
    mv = analyze_momentum_volume(x)
    mtf = evaluate_multi_timeframe(x)

    raw: list[dict[str, Any] | None] = []

    def add_buy(name: str, stop: float, rr: float, conf: float, reason: str, ev: dict[str, Any] | None = None) -> None:
        if stop >= c:
            stop = c - atr_v
        risk = c - stop
        raw.append(_candidate(name, "BUY", c, stop, c + rr * risk, conf, reason, ev, ts))

    def add_sell(name: str, stop: float, rr: float, conf: float, reason: str, ev: dict[str, Any] | None = None) -> None:
        if not allow_short:
            return
        if stop <= c:
            stop = c + atr_v
        risk = stop - c
        raw.append(_candidate(name, "SELL", c, stop, c - rr * risk, conf, reason, ev, ts))

    # 1-2. Opening Range Breakout / Breakdown
    if orb["or_high"] and c > orb["or_high"] and float(prev["close"]) <= orb["or_high"]:
        add_buy("opening_range_breakout", min(float(r["low"]), orb["or_high"]) - 0.1 * atr_v, 2.0, 0.68, "Close broke above opening range high", orb)
    if orb["or_low"] and c < orb["or_low"] and float(prev["close"]) >= orb["or_low"]:
        add_sell("opening_range_breakdown", max(float(r["high"]), orb["or_low"]) + 0.1 * atr_v, 2.0, 0.68, "Close broke below opening range low", orb)

    # 3-4. Previous-day high/low (fallback to prior 20-bar high/low)
    dc_h = float(r["dc_upper"]) if pd.notna(r["dc_upper"]) else float(x["high"].iloc[-21:-1].max())
    dc_l = float(r["dc_lower"]) if pd.notna(r["dc_lower"]) else float(x["low"].iloc[-21:-1].min())
    if c > dc_h and float(prev["close"]) <= dc_h:
        add_buy("previous_day_high_breakout", dc_h - 0.8 * atr_v, 2.0, 0.66, "Breakout above prior range high", {"level": dc_h})
    if c < dc_l and float(prev["close"]) >= dc_l:
        add_sell("previous_day_low_breakdown", dc_l + 0.8 * atr_v, 2.0, 0.66, "Breakdown below prior range low", {"level": dc_l})

    # 5-6. VWAP Reclaim / Rejection
    if mv["vwap_reclaim"]:
        add_buy("vwap_reclaim", min(float(r["low"]), vwap_v) - 0.2 * atr_v, 2.0, 0.70, "Close reclaimed session VWAP", {"vwap": vwap_v})
    if mv["vwap_rejection"]:
        add_sell("vwap_rejection", max(float(r["high"]), vwap_v) + 0.2 * atr_v, 2.0, 0.70, "Price rejected session VWAP", {"vwap": vwap_v})

    # 7-8. EMA Trend Following / EMA Pullback
    if ema9 > ema21 > ema50 and c > vwap_v and 50 <= rsi_v <= 72:
        add_buy("ema_trend_following", c - 1.2 * atr_v, 2.0, 0.72, "EMA stack bullish above VWAP with healthy RSI")
    if ema9 > ema21 and float(prev["close"]) <= float(prev["ema9"]) and c > ema9:
        add_buy("ema_pullback", min(float(r["low"]), float(prev["low"])), 2.0, 0.69, "Bullish reclaim of EMA9 pullback in uptrend")

    # 9-10. Momentum Breakout & RVOL Breakout
    if c > float(prev["close"]) and rsi_v >= 55 and rsi_v <= 75 and mv["momentum_accelerating"]:
        add_buy("momentum_breakout", c - atr_v, 2.0, 0.65, "Accelerating bullish momentum with RSI confirmation")
    if c > dc_h and rvol >= 1.5:
        add_buy("relative_volume_breakout", c - atr_v, 2.2, 0.74, "Range breakout supported by elevated relative volume", {"rvol": round(rvol, 2)})

    # 11-26. Chart Pattern Strategies
    chart_mapping = [
        ("bull_flag", "bull_flag_breakout", "BUY"),
        ("bear_flag", "bear_flag_breakdown", "SELL"),
        ("bull_pennant", "bull_pennant_breakout", "BUY"),
        ("bear_pennant", "bear_pennant_breakdown", "SELL"),
        ("ascending_triangle", "triangle_breakout", "BUY"),
        ("descending_triangle", "triangle_breakdown", "SELL"),
        ("rectangle", "rectangle_breakout", "BUY"),
        ("rectangle", "rectangle_breakdown", "SELL"),
        ("rising_wedge", "rising_wedge_reversal", "SELL"),
        ("falling_wedge", "falling_wedge_reversal", "BUY"),
        ("double_top", "double_top_reversal", "SELL"),
        ("double_bottom", "double_bottom_reversal", "BUY"),
        ("triple_top", "triple_top_reversal", "SELL"),
        ("triple_bottom", "triple_bottom_reversal", "BUY"),
        ("head_and_shoulders", "head_and_shoulders_reversal", "SELL"),
        ("inverse_head_and_shoulders", "inverse_head_and_shoulders_reversal", "BUY"),
    ]
    for pat_name, strat_name, side in chart_mapping:
        if pat_name in pat_map:
            p = pat_map[pat_name]
            if side == "BUY" and c >= float(p["invalidation_level"]):
                add_buy(strat_name, float(p["invalidation_level"]), 2.0, float(p["confidence"]), p["evidence"], p)
            elif side == "SELL" and c <= float(p["invalidation_level"]):
                add_sell(strat_name, float(p["invalidation_level"]), 2.0, float(p["confidence"]), p["evidence"], p)

    # 27-28. Candlestick Reversal & Inside Bar Breakout
    for ck in recent_candles:
        if ck["pattern"] in {"bullish_engulfing", "morning_star", "hammer", "piercing_line", "three_white_soldiers"}:
            add_buy("candlestick_reversal", ck["invalidation_level"], 2.0, ck["confidence"], f"Detected {ck['pattern']}", ck)
        elif ck["pattern"] in {"bearish_engulfing", "evening_star", "shooting_star", "dark_cloud_cover", "three_black_crows"}:
            add_sell("candlestick_reversal", ck["invalidation_level"], 2.0, ck["confidence"], f"Detected {ck['pattern']}", ck)
        elif ck["pattern"] == "inside_bar":
            add_buy("inside_bar_breakout", float(r["low"]), 2.0, 0.58, "Inside bar compression setup", ck)

    # 29-30. Support Bounce / Resistance Rejection
    if abs(float(r["low"]) - ms["support"]) / max(c, 1e-9) <= 0.005 and c > float(r["open"]):
        add_buy("support_bounce", ms["support"] - 0.5 * atr_v, 2.0, 0.64, "Bullish bounce near structural support", {"support": ms["support"]})
    if abs(float(r["high"]) - ms["resistance"]) / max(c, 1e-9) <= 0.005 and c < float(r["open"]):
        add_sell("resistance_rejection", ms["resistance"] + 0.5 * atr_v, 2.0, 0.64, "Bearish rejection near structural resistance", {"resistance": ms["resistance"]})

    # 31-33. SMC Liquidity Sweep & Traps
    if smc["bullish_liquidity_sweep"]:
        add_buy("liquidity_sweep_reversal", float(r["low"]) - 0.2 * atr_v, 2.2, 0.72, "Sell-side sweep and reclaim inside range")
        add_buy("failed_breakdown_trap", float(r["low"]) - 0.2 * atr_v, 2.0, 0.70, "Failed breakdown reclaimed prior low")
    if smc["bearish_liquidity_sweep"]:
        add_sell("liquidity_sweep_reversal", float(r["high"]) + 0.2 * atr_v, 2.2, 0.72, "Buy-side sweep and rejection inside range")
        add_sell("failed_breakout_trap", float(r["high"]) + 0.2 * atr_v, 2.0, 0.70, "Failed breakout rejected below prior high")

    # 34. CHoCH + BOS Confirmation
    if ms["bos_bullish"] or ms["choch_bullish"]:
        add_buy("choch_bos_confirmation", ms["support"], 2.0, 0.67, "Bullish structural break/shift detected", ms)
    if ms["bos_bearish"] or ms["choch_bearish"]:
        add_sell("choch_bos_confirmation", ms["resistance"], 2.0, 0.67, "Bearish structural break/shift detected", ms)

    # 35. FVG Retest
    for fvg in smc["fair_value_gaps"]:
        if not fvg["mitigated"] and fvg["direction"] == "bullish" and fvg["low"] <= c <= fvg["high"]:
            add_buy("fvg_retest", fvg["low"] - 0.2 * atr_v, 2.0, 0.66, "Price retesting unmitigated bullish FVG", fvg)
        if not fvg["mitigated"] and fvg["direction"] == "bearish" and fvg["low"] <= c <= fvg["high"]:
            add_sell("fvg_retest", fvg["high"] + 0.2 * atr_v, 2.0, 0.66, "Price retesting unmitigated bearish FVG", fvg)

    # 36. Supply / Demand (Order Block Candidate) Retest
    for ob in smc["order_block_candidates"]:
        if ob["direction"] == "bullish_ob_candidate" and ob["low"] <= c <= ob["high"]:
            add_buy("supply_demand_retest", ob["low"] - 0.2 * atr_v, 2.0, 0.65, "Retest of bullish order-block candidate", ob)
        if ob["direction"] == "bearish_ob_candidate" and ob["low"] <= c <= ob["high"]:
            add_sell("supply_demand_retest", ob["high"] + 0.2 * atr_v, 2.0, 0.65, "Retest of bearish order-block candidate", ob)

    # 37-39. Trend Continuation, Range Trading, Pullback Continuation
    if ms["trend"] == "uptrend" and c > ema21 and rsi_v >= 50:
        add_buy("trend_continuation", c - 1.1 * atr_v, 2.0, 0.66, "HH/HL uptrend continuation above EMA21")
    if ms["trend"] == "range" and abs(c - ms["support"]) <= abs(ms["resistance"] - c):
        add_buy("range_trading", ms["support"] - 0.3 * atr_v, 1.8, 0.58, "Mean-reversion long near range support")
    if ms["trend"] == "uptrend" and float(r["low"]) <= ema21 <= c:
        add_buy("pullback_continuation", float(r["low"]) - 0.2 * atr_v, 2.0, 0.68, "Pullback held EMA21 in HH/HL uptrend")

    # 40. Multi-Timeframe Confluence
    if mtf["alignment"] in {"aligned_bullish", "leaning_bullish"} and c > vwap_v:
        add_buy("multi_timeframe_confluence", c - 1.2 * atr_v, 2.2, 0.75, f"MTF alignment: {mtf['alignment']}", mtf)
    if mtf["alignment"] in {"aligned_bearish", "leaning_bearish"} and c < vwap_v:
        add_sell("multi_timeframe_confluence", c + 1.2 * atr_v, 2.2, 0.75, f"MTF alignment: {mtf['alignment']}", mtf)

    candidates = [
        item for item in raw
        if item is not None and item["risk_reward"] + 1e-9 >= min_rr
    ]
    candidates.sort(key=lambda d: (d["confidence"], d["risk_reward"]), reverse=True)
    for item in candidates:
        item["symbol"] = symbol

    return {
        "symbol": symbol,
        "timestamp": ts,
        "strategies_evaluated": len(STRATEGY_PLAYBOOK),
        "candidates": candidates,
        "market_structure": ms,
        "momentum_volume": mv,
        "multi_timeframe": mtf,
        "candlestick_count": len(recent_candles),
        "chart_pattern_count": len(chart_pats),
        "decision": "REVIEW_FOR_PAPER_ONLY" if candidates else "NO_TRADE",
        "mode": "PAPER_ONLY",
    }
