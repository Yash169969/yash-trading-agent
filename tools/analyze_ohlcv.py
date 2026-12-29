"""Run the full paper-only NSE analysis pipeline on an OHLCV CSV file."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from market_data.csv_loader import load_ohlcv_csv
from agent.pipeline import run_full_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="CSV with timestamp, open, high, low, close, volume")
    parser.add_argument("--symbol", required=True, help="NSE symbol label, e.g. RELIANCE")
    parser.add_argument("--capital", type=float, default=1000.0)
    parser.add_argument("--max-risk", type=float, default=10.0)
    parser.add_argument("--max-daily-loss", type=float, default=30.0)
    parser.add_argument("--allow-short", action="store_true", help="Enable candidate analysis for shorts; not order execution")
    args = parser.parse_args()

    candles = load_ohlcv_csv(args.csv_path)
    config = {
        "paper_only": True,
        "starting_capital": args.capital,
        "max_risk_per_trade": args.max_risk,
        "max_daily_loss": args.max_daily_loss,
        "allow_short_selling": args.allow_short,
        "minimum_reward_to_risk": 2.0,
    }
    result = run_full_pipeline(args.symbol.upper(), candles, config=config, data_source="CACHED")
    print(json.dumps(result, indent=2, default=str))
    print("\nPAPER ONLY: no broker order was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
