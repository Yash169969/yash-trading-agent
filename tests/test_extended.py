import tempfile, unittest
from pathlib import Path
import pandas as pd
from agent.patterns import detect_candles, detect_structure
from storage.paper_ledger import PaperLedger
from backtesting.engine import run_stop_target_backtest

class ExtendedTests(unittest.TestCase):
    def test_pattern_validation(self):
        df = pd.DataFrame({"open":[10,10,10], "high":[11,11,11], "low":[9,9,9], "close":[10,10.1,9.9], "volume":[1,2,3]})
        self.assertIsInstance(detect_candles(df), list)
        self.assertIn("bias", detect_structure(df))
    def test_sqlite_ledger_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = PaperLedger(str(Path(d)/"ledger.db"))
            trade_id = ledger.open_trade("TEST", "BUY", 2, 100, 99, 102)
            pnl = ledger.close_trade(trade_id, 101)
            self.assertEqual(pnl, 2.0)
            self.assertEqual(len(ledger.list_trades()), 1)
    def test_backtest_short_input(self):
        df = pd.DataFrame({"open":[1]*10,"high":[2]*10,"low":[.5]*10,"close":[1.2]*10})
        result = run_stop_target_backtest(df)
        self.assertEqual(result["metrics"]["trade_count"], 0)
if __name__ == "__main__": unittest.main()
