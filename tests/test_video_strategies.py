"""Tests for transcript-grounded video strategies and updated knowledge records."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from agent.video_strategies import (
    detect_cup_and_handle,
    detect_broadening_formation,
    detect_channel,
    evaluate_video_strategies,
)


def _df(n: int = 80, seed: int = 9) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-12-01 09:15", periods=n, freq="5min", tz="Asia/Kolkata")
    base = 100.0 + np.linspace(0, 8, n) + np.sin(np.linspace(0, 4 * np.pi, n)) * 2.0
    close = base + rng.normal(0, 0.2, n)
    open_ = np.roll(close, 1)
    open_[0] = close[0] - 0.1
    high = np.maximum(open_, close) + rng.uniform(0.1, 0.5, n)
    low = np.minimum(open_, close) - rng.uniform(0.1, 0.5, n)
    vol = rng.integers(800, 3000, n).astype(float)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": vol}, index=idx)


class TestVideoStrategies(unittest.TestCase):
    def test_video_strategy_runner(self):
        out = evaluate_video_strategies("SBIN", _df(90), allow_short=False, min_rr=2.0)
        self.assertEqual(out["mode"], "PAPER_ONLY")
        self.assertIn("candidates", out)
        self.assertIn("extra_patterns", out)

    def test_pattern_helpers_run_cleanly(self):
        df = _df(80)
        self.assertTrue(detect_cup_and_handle(df) is None or isinstance(detect_cup_and_handle(df), dict))
        self.assertTrue(detect_broadening_formation(df) is None or isinstance(detect_broadening_formation(df), dict))
        self.assertTrue(detect_channel(df) is None or isinstance(detect_channel(df), dict))

    def test_transcripts_marked_verified_in_registry(self):
        vc = Path(__file__).resolve().parents[1] / "knowledge" / "video_course"
        reg = json.loads((vc / "video_source_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["unique_video_count"], 10)
        for v in reg["videos"]:
            self.assertEqual(v["transcript_status"], "VERIFIED_FULL_TRANSCRIPT")
            self.assertGreater(v["word_count"], 1000)


if __name__ == "__main__":
    unittest.main()
