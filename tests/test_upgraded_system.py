"""Comprehensive unit & integration tests for all upgraded NSE intraday modules."""
from __future__ import annotations

import json
import os
import unittest
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from agent.technical_library import (
    compute_all_indicators,
    classic_pivots,
    fibonacci_levels,
    opening_range,
    validate_ohlcv_df,
)
from agent.advanced_patterns import (
    detect_all_candlesticks,
    detect_chart_patterns,
    analyze_market_structure,
    detect_liquidity_and_smc,
)
from agent.momentum_volume import analyze_momentum_volume
from agent.multi_timeframe import resample_ohlcv, evaluate_multi_timeframe
from agent.strategy_playbook import STRATEGY_PLAYBOOK, list_playbook_strategies
from agent.strategy_lab import evaluate_all_strategies
from agent.risk_manager import RiskManager, RiskLimits, RiskState
from agent.pipeline import run_full_pipeline
from market_data.nse_calendar import (
    round_to_tick,
    is_trading_day,
    is_market_open,
    estimate_intraday_costs,
    opening_gap_info,
)
from brokers.upstox_adapter import UpstoxAdapter, UpstoxConfig
from backtesting.advanced_engine import (
    run_advanced_backtest,
    walk_forward_validation,
    AdvancedBacktestConfig,
)


def make_synthetic_df(n: int = 120, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-12-01 09:15", periods=n, freq="5min", tz="Asia/Kolkata")
    trend = np.linspace(0, 12, n) + np.sin(np.linspace(0, 6 * np.pi, n)) * 3.0
    close = 100.0 + trend + rng.normal(0, 0.35, n)
    open_ = np.roll(close, 1)
    open_[0] = close[0] - 0.2
    high = np.maximum(open_, close) + rng.uniform(0.1, 0.8, n)
    low = np.minimum(open_, close) - rng.uniform(0.1, 0.8, n)
    volume = rng.integers(500, 4000, n).astype(float)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=idx)


class TestTechnicalLibrary(unittest.TestCase):
    def test_all_indicators_compute(self):
        df = make_synthetic_df(80)
        out = compute_all_indicators(df)
        for col in ["sma20", "ema9", "ema21", "wma20", "atr14", "rsi14", "vwap", "macd", "bb_upper", "kc_upper", "dc_upper", "adx", "supertrend", "stoch_k", "obv", "mfi14", "cmf20", "cci20", "roc10", "rvol"]:
            self.assertIn(col, out.columns)
        self.assertTrue(pd.notna(out["rsi14"].iloc[-1]))
        self.assertTrue(0.0 <= float(out["rsi14"].iloc[-1]) <= 100.0)

    def test_pivots_fib_orb(self):
        p = classic_pivots(110.0, 90.0, 100.0)
        self.assertEqual(p["pivot"], 100.0)
        f = fibonacci_levels(120.0, 100.0)
        self.assertEqual(f["retracements_from_high"]["0.500"], 110.0)
        orb = opening_range(make_synthetic_df(40), bars=3)
        self.assertIsNotNone(orb["or_high"])
        self.assertGreater(orb["or_high"], orb["or_low"])

    def test_invalid_ohlcv_raises(self):
        bad = make_synthetic_df(10)
        bad.iloc[0, bad.columns.get_loc("high")] = 1.0
        with self.assertRaises(ValueError):
            validate_ohlcv_df(bad)


class TestPatternsAndStructure(unittest.TestCase):
    def test_candlesticks_and_structure(self):
        df = make_synthetic_df(90)
        candles = detect_all_candlesticks(df)
        self.assertIsInstance(candles, list)
        for c in candles:
            self.assertIn("pattern", c)
            self.assertIn("invalidation_level", c)
        ms = analyze_market_structure(df, window=3)
        self.assertIn(ms["trend"], {"uptrend", "downtrend", "range"})
        smc = detect_liquidity_and_smc(df)
        self.assertIn("fair_value_gaps", smc)
        self.assertIn("disclaimer", smc)
        pats = detect_chart_patterns(df)
        self.assertIsInstance(pats, list)


class TestMomentumAndMTF(unittest.TestCase):
    def test_momentum_and_mtf(self):
        df = make_synthetic_df(100)
        mv = analyze_momentum_volume(df)
        self.assertTrue(mv["completed_bars_only"])
        resampled = resample_ohlcv(df, "15m")
        self.assertGreater(len(resampled), 5)
        mtf = evaluate_multi_timeframe(df, higher_timeframes=("15m", "1h"))
        self.assertIn("alignment", mtf)


class TestStrategyLabAndPipeline(unittest.TestCase):
    def test_40_strategies_registered(self):
        self.assertEqual(len(STRATEGY_PLAYBOOK), 40)
        self.assertEqual(len(list_playbook_strategies()), 40)

    def test_evaluate_all_strategies(self):
        df = make_synthetic_df(100)
        res = evaluate_all_strategies("RELIANCE", df, allow_short=False, min_rr=2.0)
        self.assertEqual(res["strategies_evaluated"], 40)
        self.assertEqual(res["mode"], "PAPER_ONLY")
        self.assertIn(res["decision"], {"REVIEW_FOR_PAPER_ONLY", "NO_TRADE"})

    def test_full_pipeline_runs_end_to_end(self):
        df = make_synthetic_df(100)
        out = run_full_pipeline("TCS", df, {"starting_capital": 5000, "max_risk_per_trade": 50}, data_source="SIMULATED")
        self.assertTrue(out["no_order_sent"])
        self.assertEqual(out["data_source"], "SIMULATED")
        self.assertGreaterEqual(out["catalog_summary"]["total_rules"], 1)

    def test_pipeline_blocks_live_mode(self):
        df = make_synthetic_df(40)
        with self.assertRaises(RuntimeError):
            run_full_pipeline("TCS", df, {"paper_only": False})


class TestRiskAndNSE(unittest.TestCase):
    def test_risk_manager_controls(self):
        rm = RiskManager(RiskLimits(starting_capital=1000, max_risk_per_trade_abs=10, max_trades_per_day=2))
        state = RiskState(peak_equity=1000, current_equity=1000)
        ok = rm.evaluate_trade("INFY", "BUY", 100.0, 95.0, 112.0, state, order_key="k1")
        self.assertTrue(ok["approved"])
        self.assertEqual(ok["quantity"], 2)
        dup = rm.evaluate_trade("INFY", "BUY", 100.0, 95.0, 112.0, state, order_key="k1")
        self.assertFalse(dup["approved"])

        rm.limits.kill_switch_active = True
        killed = rm.evaluate_trade("INFY", "BUY", 100.0, 95.0, 112.0, state)
        self.assertFalse(killed["approved"])

    def test_nse_calendar_and_costs(self):
        self.assertEqual(round_to_tick(100.03, 0.05), 100.05)
        self.assertFalse(is_trading_day("2026-01-26"))
        self.assertTrue(is_market_open(datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc).astimezone()))
        costs = estimate_intraday_costs(100.0, 105.0, 10)
        self.assertGreater(costs["total_charges"], 0.0)
        self.assertEqual(opening_gap_info(100.0, 101.0)["type"], "gap_up")


class TestUpstoxAndBacktest(unittest.TestCase):
    def test_upstox_adapter_specs_and_guard(self):
        cfg = UpstoxConfig(api_key="test_key", api_secret="test_secret", access_token="tok")
        ad = UpstoxAdapter(cfg)
        url = ad.get_authorization_url("state123")
        self.assertIn("api.upstox.com/v2/login/authorization/dialog", url)
        class Response:
            ok = True
            def json(self):
                return {"status": "success", "data": {"candles": []}}

        ad.session.get = lambda *args, **kwargs: Response()
        ad.get_historical_candles("NSE_EQ|INE848E01016", "minutes", 5, "2026-12-28", "2026-12-20")
        historical_url = ad.session.get.__self__ if hasattr(ad.session.get, "__self__") else None
        # The adapter makes authenticated HTTP requests rather than returning a request spec.
        self.assertFalse(ad.config.live_trading_enabled)
        ad.get_intraday_candles("NSE_EQ|INE848E01016", "minutes", 1)
        tok_req = ad.build_token_exchange_request("authcode1")
        self.assertEqual(tok_req["method"], "POST")
        with self.assertRaises(RuntimeError):
            ad.place_order_guard()

    def test_advanced_backtest_and_walk_forward(self):
        df = make_synthetic_df(150, seed=7)
        res = run_advanced_backtest(df, AdvancedBacktestConfig(initial_capital=10000.0))
        self.assertFalse(res["look_ahead_bias"])
        self.assertIn("sharpe_ratio", res["metrics"])
        self.assertIn("sortino_ratio", res["metrics"])
        wf = walk_forward_validation(df, splits=2)
        self.assertGreaterEqual(len(wf["windows"]), 1)

    def test_video_course_knowledge_present(self):
        root = Path(__file__).resolve().parents[1] / "knowledge" / "video_course"
        reg = json.loads((root / "video_source_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["unique_video_count"], 10)
        self.assertEqual(len(reg["videos"]), 10)
        for i in range(1, 11):
            self.assertTrue((root / f"VIDEO_{i:02d}_COMPLETE_NOTES.md").exists())


if __name__ == "__main__":
    unittest.main()
