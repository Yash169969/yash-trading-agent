"""Unified end-to-end AI-assisted paper-trading decision pipeline."""
from __future__ import annotations

from typing import Any
import pandas as pd

from .technical_library import compute_all_indicators, validate_ohlcv_df
from .advanced_patterns import (
    detect_all_candlesticks,
    detect_chart_patterns,
    analyze_market_structure,
    detect_liquidity_and_smc,
)
from .momentum_volume import analyze_momentum_volume
from .multi_timeframe import evaluate_multi_timeframe
from .strategy_lab import evaluate_all_strategies
from .video_strategies import evaluate_video_strategies
from .risk_manager import RiskManager, RiskLimits, RiskState
from .knowledge import load_knowledge
from .rule_catalog import catalog_summary


def run_full_pipeline(
    symbol: str,
    df: pd.DataFrame,
    config: dict[str, Any] | None = None,
    data_source: str = "SIMULATED",
    risk_state: RiskState | None = None,
) -> dict[str, Any]:
    """Run validation -> indicators -> patterns -> structure -> SMC -> MTF -> 40 strategies -> risk gate."""
    cfg = config or {}
    if cfg.get("paper_only", True) is not True:
        raise RuntimeError("Safety stop: paper_only must remain True.")
    if data_source not in {"LIVE", "DELAYED", "CACHED", "SIMULATED"}:
        raise ValueError("data_source must be LIVE, DELAYED, CACHED, or SIMULATED")

    x = validate_ohlcv_df(df, min_bars=30)
    enriched = compute_all_indicators(x)
    candles = detect_all_candlesticks(enriched)
    chart_patterns = detect_chart_patterns(enriched)
    structure = analyze_market_structure(enriched, window=3)
    smc = detect_liquidity_and_smc(enriched)
    mv = analyze_momentum_volume(enriched)
    mtf = evaluate_multi_timeframe(enriched)

    allow_short = bool(cfg.get("allow_short_selling", False))
    min_rr = float(cfg.get("minimum_reward_to_risk", 2.0))
    lab = evaluate_all_strategies(symbol, enriched, allow_short=allow_short, min_rr=min_rr)
    vid_lab = evaluate_video_strategies(symbol, enriched, allow_short=allow_short, min_rr=min_rr)
    all_cands = lab["candidates"] + vid_lab["candidates"]

    rm = RiskManager(
        RiskLimits(
            starting_capital=float(cfg.get("starting_capital", 1000.0)),
            max_risk_per_trade_abs=float(cfg.get("max_risk_per_trade", 10.0)),
            max_daily_loss=float(cfg.get("max_daily_loss", 30.0)),
            max_trades_per_day=int(cfg.get("max_trades_per_day", 3)),
            max_consecutive_losses=int(cfg.get("max_consecutive_losses", 2)),
            min_reward_to_risk=min_rr,
            allow_short_selling=allow_short,
        )
    )
    state = risk_state or RiskState(
        peak_equity=float(cfg.get("starting_capital", 1000.0)),
        current_equity=float(cfg.get("starting_capital", 1000.0)),
    )

    approved, rejected = [], []
    for cand in all_cands:
        gate = rm.evaluate_trade(
            symbol=symbol,
            side=cand["signal"],
            entry=cand["entry"],
            stop_loss=cand["stop_loss"],
            target=cand["target"],
            state=state,
            order_key=f"{symbol}:{cand['strategy']}:{cand['timestamp']}",
        )
        if gate["approved"]:
            approved.append({**cand, **gate})
        else:
            rejected.append({"strategy": cand["strategy"], "reason": gate["reason"]})

    return {
        "symbol": symbol,
        "timestamp": str(enriched.index[-1]),
        "data_source": data_source,
        "mode": "PAPER_ONLY",
        "decision": "REVIEW_FOR_PAPER_ONLY" if approved else "NO_TRADE",
        "market_structure": structure,
        "momentum_volume": mv,
        "multi_timeframe": mtf,
        "candlestick_hits": len(candles),
        "recent_candlesticks": candles[-5:],
        "chart_patterns": chart_patterns,
        "smc_liquidity": smc,
        "strategies_evaluated": lab["strategies_evaluated"],
        "video_strategies_candidates": len(vid_lab["candidates"]),
        "video_extra_patterns": vid_lab["extra_patterns"],
        "approved_candidates": approved,
        "rejected_candidates": rejected,
        "knowledge_files_loaded": sorted(load_knowledge().keys()),
        "catalog_summary": catalog_summary(),
        "no_order_sent": True,
    }
