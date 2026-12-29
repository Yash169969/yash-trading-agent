"""Run the deterministic market-intelligence pipeline on bundled demo candles."""
from pathlib import Path
import json
import sys
import pandas as pd
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from agent.intelligence import analyze_market
from agent.decision_engine_v2 import score_setup

DATA = PROJECT_ROOT / "examples" / "engine_test_ohlcv.csv"
df = pd.read_csv(DATA, parse_dates=["timestamp"]).set_index("timestamp")
analysis = analyze_market(df)
decision = score_setup(df, side="BUY", config={"paper_only": True, "minimum_setup_score": 5})
print("=== MARKET ANALYSIS ===")
print(json.dumps(analysis, indent=2, default=str))
print("=== PAPER-ONLY SETUP EVALUATION ===")
print(json.dumps(decision, indent=2, default=str))
assert decision.get("no_order_sent") is True, "Safety check failed: order routing must remain disabled"
assert decision.get("decision") in {"REVIEW_FOR_PAPER_ONLY", "WAIT_OR_REJECT"}
print("ENGINE DEMO PASSED — analysis completed; no broker order was sent.")
