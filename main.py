import json
import os
from pathlib import Path

from agent.decision_engine import evaluate_symbol
from market_data.demo import make_demo_candles

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"


def load_config():
    defaults = {
        "starting_capital": 1000.0,
        "max_risk_per_trade": 10.0,
        "max_daily_loss": 30.0,
        "max_trades_per_day": 3,
        "max_consecutive_losses": 2,
        "allow_short_selling": False,
        "paper_only": True,
        "minimum_reward_to_risk": 2.0,
    }
    if CONFIG_FILE.exists():
        with CONFIG_FILE.open("r", encoding="utf-8") as f:
            supplied = json.load(f)
        if isinstance(supplied, dict):
            defaults.update({k: supplied[k] for k in defaults if k in supplied})
    return defaults


def main():
    print("=" * 64)
    print("NSE AI INTRADAY — AI-ASSISTED PAPER-TRADING FOUNDATION")
    print("MODE: PAPER ONLY | NO BROKER ORDERS")
    print("=" * 64)

    config = load_config()
    if config.get("paper_only") is not True:
        raise RuntimeError("Safety stop: paper_only must remain true.")

    # Scheduled jobs must never silently create fake trades. The current
    # executable pipeline still imports synthetic demo candles, not Upstox
    # market data, so scheduled execution is deliberately blocked until a
    # verified read-only Upstox feed is implemented.
    if os.getenv("GITHUB_EVENT_NAME") == "schedule":
        raise RuntimeError(
            "Scheduled run blocked safely: this repository's main.py still "
            "uses synthetic demo candles. No paper trades were generated. "
            "Implement and validate the read-only Upstox market-data adapter "
            "before enabling scheduled trading runs."
        )

    print(f"Virtual capital: Rs. {config['starting_capital']:.2f}")
    print(f"Maximum risk/trade: Rs. {config['max_risk_per_trade']:.2f}")
    print(f"Maximum daily loss: Rs. {config['max_daily_loss']:.2f}")
    print(f"Maximum trades/day: {config['max_trades_per_day']}")
    print("Note: daily limits are configured but not yet persisted across workflow runs.")

    candles = make_demo_candles()
    result = evaluate_symbol("DEMO", candles, config)

    print("\nKnowledge files loaded:")
    for name in result.get("knowledge_files_loaded", []):
        print(f"  - {name}")

    print("\nApproved paper candidates:")
    if not result["approved_candidates"]:
        print("  No candidate passed validation.")
    for item in result["approved_candidates"]:
        print(f"\nStrategy: {item['strategy']}")
        print(f"Signal: {item['signal']}")
        print(f"Entry: Rs. {item['entry']:.2f}")
        print(f"Stop loss: Rs. {item['stop_loss']:.2f}")
        print(f"Target: Rs. {item['target']:.2f}")
        print(f"Quantity: {item['quantity']}")
        print(f"Planned risk: Rs. {item['planned_risk']:.2f}")
        print(f"Planned reward: Rs. {item['planned_reward']:.2f}")
        print(f"Reason: {item['reason']}")

    if result["rejected"]:
        print(f"\nRejected candidates: {len(result['rejected'])}")
        for item in result["rejected"]:
            c = item.get("candidate", {})
            print(f"  - {c.get('strategy', 'unknown')}: {item['reason']}")

    print("\nSynthetic software test only. No live NSE data and no broker orders.")
    print("=" * 64)


if __name__ == "__main__":
    main()
