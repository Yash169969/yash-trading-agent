"""Structured playbook metadata for all 40 NSE intraday strategies."""
from __future__ import annotations

STRATEGY_PLAYBOOK: dict[str, dict[str, object]] = {
    "opening_range_breakout": {"regime": "trend_or_expansion", "direction": "BUY", "min_rr": 2.0, "group": "opening_range"},
    "opening_range_breakdown": {"regime": "trend_or_expansion", "direction": "SELL", "min_rr": 2.0, "group": "opening_range"},
    "previous_day_high_breakout": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "key_levels"},
    "previous_day_low_breakdown": {"regime": "downtrend", "direction": "SELL", "min_rr": 2.0, "group": "key_levels"},
    "vwap_reclaim": {"regime": "uptrend_or_recovery", "direction": "BUY", "min_rr": 2.0, "group": "vwap"},
    "vwap_rejection": {"regime": "downtrend_or_weakness", "direction": "SELL", "min_rr": 2.0, "group": "vwap"},
    "ema_trend_following": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "trend"},
    "ema_pullback": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "pullback"},
    "momentum_breakout": {"regime": "expansion", "direction": "BUY", "min_rr": 2.0, "group": "momentum"},
    "relative_volume_breakout": {"regime": "expansion", "direction": "BUY", "min_rr": 2.0, "group": "volume"},
    "bull_flag_breakout": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "chart_pattern"},
    "bear_flag_breakdown": {"regime": "downtrend", "direction": "SELL", "min_rr": 2.0, "group": "chart_pattern"},
    "bull_pennant_breakout": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "chart_pattern"},
    "bear_pennant_breakdown": {"regime": "downtrend", "direction": "SELL", "min_rr": 2.0, "group": "chart_pattern"},
    "triangle_breakout": {"regime": "compression", "direction": "BUY", "min_rr": 2.0, "group": "chart_pattern"},
    "triangle_breakdown": {"regime": "compression", "direction": "SELL", "min_rr": 2.0, "group": "chart_pattern"},
    "rectangle_breakout": {"regime": "range", "direction": "BUY", "min_rr": 2.0, "group": "chart_pattern"},
    "rectangle_breakdown": {"regime": "range", "direction": "SELL", "min_rr": 2.0, "group": "chart_pattern"},
    "rising_wedge_reversal": {"regime": "uptrend_exhaustion", "direction": "SELL", "min_rr": 2.0, "group": "chart_pattern"},
    "falling_wedge_reversal": {"regime": "downtrend_exhaustion", "direction": "BUY", "min_rr": 2.0, "group": "chart_pattern"},
    "double_top_reversal": {"regime": "resistance", "direction": "SELL", "min_rr": 2.0, "group": "reversal"},
    "double_bottom_reversal": {"regime": "support", "direction": "BUY", "min_rr": 2.0, "group": "reversal"},
    "triple_top_reversal": {"regime": "resistance", "direction": "SELL", "min_rr": 2.0, "group": "reversal"},
    "triple_bottom_reversal": {"regime": "support", "direction": "BUY", "min_rr": 2.0, "group": "reversal"},
    "head_and_shoulders_reversal": {"regime": "distribution", "direction": "SELL", "min_rr": 2.0, "group": "reversal"},
    "inverse_head_and_shoulders_reversal": {"regime": "accumulation", "direction": "BUY", "min_rr": 2.0, "group": "reversal"},
    "candlestick_reversal": {"regime": "context_reversal", "direction": "BOTH", "min_rr": 2.0, "group": "candlestick"},
    "inside_bar_breakout": {"regime": "compression", "direction": "BOTH", "min_rr": 2.0, "group": "candlestick"},
    "support_bounce": {"regime": "range_or_uptrend", "direction": "BUY", "min_rr": 2.0, "group": "structure"},
    "resistance_rejection": {"regime": "range_or_downtrend", "direction": "SELL", "min_rr": 2.0, "group": "structure"},
    "liquidity_sweep_reversal": {"regime": "stop_run", "direction": "BOTH", "min_rr": 2.0, "group": "smc"},
    "failed_breakout_trap": {"regime": "trap", "direction": "SELL", "min_rr": 2.0, "group": "smc"},
    "failed_breakdown_trap": {"regime": "trap", "direction": "BUY", "min_rr": 2.0, "group": "smc"},
    "choch_bos_confirmation": {"regime": "transition", "direction": "BOTH", "min_rr": 2.0, "group": "structure"},
    "fvg_retest": {"regime": "imbalance_retest", "direction": "BOTH", "min_rr": 2.0, "group": "smc"},
    "supply_demand_retest": {"regime": "zone_retest", "direction": "BOTH", "min_rr": 2.0, "group": "structure"},
    "trend_continuation": {"regime": "strong_trend", "direction": "BUY", "min_rr": 2.0, "group": "trend"},
    "range_trading": {"regime": "range", "direction": "BOTH", "min_rr": 1.8, "group": "range"},
    "pullback_continuation": {"regime": "uptrend", "direction": "BUY", "min_rr": 2.0, "group": "pullback"},
    "multi_timeframe_confluence": {"regime": "aligned_trend", "direction": "BOTH", "min_rr": 2.0, "group": "mtf"},
}


def list_playbook_strategies() -> list[str]:
    return sorted(STRATEGY_PLAYBOOK.keys())
