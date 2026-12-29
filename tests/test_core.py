import unittest
from agent.decision_engine import validate_candidate
from strategies.common import make_candidate, valid_candles
from market_data.demo import make_demo_candles
from agent.knowledge import load_knowledge


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "starting_capital": 1000,
            "max_risk_per_trade": 10,
            "minimum_reward_to_risk": 2,
            "allow_short_selling": False,
            "paper_only": True,
        }

    def test_demo_candles_valid(self):
        self.assertTrue(valid_candles(make_demo_candles(), minimum=30))

    def test_quantity_obeys_risk_cap(self):
        candidate = make_candidate("test", "BUY", 114.70, 113.47, 117.16, "test")
        result = validate_candidate(candidate, self.config)
        self.assertTrue(result["approved"])
        self.assertEqual(result["quantity"], 8)
        self.assertLessEqual(result["planned_risk"], 10)

    def test_invalid_buy_ordering_rejected(self):
        bad = {"mode": "PAPER_ONLY", "signal": "BUY", "entry": 100,
               "stop_loss": 101, "target": 110}
        self.assertFalse(validate_candidate(bad, self.config)["approved"])

    def test_short_disabled(self):
        candidate = make_candidate("test", "SELL", 100, 101, 98, "test")
        self.assertFalse(validate_candidate(candidate, self.config)["approved"])

    def test_knowledge_loads(self):
        self.assertIn("smart_money_concepts", load_knowledge())
        self.assertIn("professional_trading", load_knowledge())


if __name__ == "__main__":
    unittest.main()
