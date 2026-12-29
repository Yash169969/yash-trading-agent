import unittest
import pandas as pd
from agent.intelligence import add_features, detect_candlesticks, analyze_market
from agent.decision_engine_v2 import score_setup
from agent.rule_catalog import load_catalog, catalog_summary

def sample():
    n=80
    close=[100+i*.15 for i in range(n)]
    return pd.DataFrame({"open":[v-.05 for v in close],"high":[v+.3 for v in close],
      "low":[v-.3 for v in close],"close":close,"volume":[1000+i*5 for i in range(n)]})

class IntelligenceTests(unittest.TestCase):
    def test_features(self):
        x=add_features(sample())
        self.assertIn("rsi14",x.columns); self.assertIn("atr14",x.columns)
    def test_analysis_paper_only(self):
        result=score_setup(sample(),"BUY",{"paper_only":True})
        self.assertTrue(result["no_order_sent"])
    def test_live_mode_blocked(self):
        with self.assertRaises(RuntimeError):
            score_setup(sample(),"BUY",{"paper_only":False})
    def test_catalog(self):
        rules=load_catalog()
        self.assertGreaterEqual(len(rules),150)
        self.assertEqual(len({r["id"] for r in rules}),len(rules))
    def test_candle_output(self):
        self.assertIsInstance(detect_candlesticks(sample()),list)

if __name__=="__main__": unittest.main()
