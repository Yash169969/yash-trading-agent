from strategies.common import valid_candles
from market_data.scanner import scan_symbol
from .knowledge import load_knowledge


def validate_candidate(candidate, config):
    """Independent paper-only validation and position sizing."""
    if not isinstance(candidate, dict) or candidate.get("mode") != "PAPER_ONLY":
        return {"approved": False, "reason": "Only PAPER_ONLY candidates are allowed."}
    side = candidate.get("signal")
    if side not in ("BUY", "SELL"):
        return {"approved": False, "reason": "Unsupported signal."}
    if side == "SELL" and not config.get("allow_short_selling", False):
        return {"approved": False, "reason": "Short selling is disabled."}
    try:
        entry = float(candidate["entry"])
        stop = float(candidate["stop_loss"])
        target = float(candidate["target"])
    except (KeyError, TypeError, ValueError):
        return {"approved": False, "reason": "Missing or invalid prices."}
    if min(entry, stop, target) <= 0:
        return {"approved": False, "reason": "Prices must be positive."}
    if side == "BUY" and not stop < entry < target:
        return {"approved": False, "reason": "BUY requires stop < entry < target."}
    if side == "SELL" and not target < entry < stop:
        return {"approved": False, "reason": "SELL requires target < entry < stop."}

    per_share_risk = abs(entry - stop)
    max_risk = float(config.get("max_risk_per_trade", 10))
    capital = float(config.get("starting_capital", config.get("capital", 1000)))
    min_rr = float(config.get("minimum_reward_to_risk", 2.0))
    if per_share_risk <= 0 or max_risk <= 0 or capital <= 0:
        return {"approved": False, "reason": "Invalid risk or capital configuration."}

    qty_by_risk = int(max_risk // per_share_risk)
    qty_by_capital = int(capital // entry)
    qty = min(qty_by_risk, qty_by_capital)
    if qty < 1:
        return {"approved": False, "reason": "Risk or capital permits zero shares."}

    planned_risk = round(qty * per_share_risk, 2)
    planned_reward = round(qty * abs(target - entry), 2)
    if planned_risk > max_risk + 1e-9:
        return {"approved": False, "reason": "Per-trade risk limit exceeded."}
    if planned_reward + 1e-9 < min_rr * planned_risk:
        return {"approved": False, "reason": "Reward-to-risk is below configured minimum."}

    return {
        "approved": True,
        "reason": "Passed independent per-trade checks; daily limits require a persistent ledger.",
        "quantity": qty,
        "planned_risk": planned_risk,
        "planned_reward": planned_reward,
    }


def evaluate_symbol(symbol, candles, config=None):
    config = config or {}
    if config.get("paper_only", True) is not True:
        raise RuntimeError("Safety stop: paper_only must remain true.")
    if not valid_candles(candles, minimum=30):
        return {"symbol": symbol, "approved_candidates": [],
                "rejected": [{"reason": "Invalid or insufficient candle data."}],
                "knowledge_files_loaded": [], "mode": "PAPER_ONLY"}

    knowledge = load_knowledge()
    candidates = scan_symbol(symbol, candles)
    approved, rejected = [], []
    for candidate in candidates:
        gate = validate_candidate(candidate, config)
        if gate["approved"]:
            approved.append({**candidate, **gate, "symbol": symbol})
        else:
            rejected.append({"candidate": candidate, **gate})
    return {
        "symbol": symbol,
        "approved_candidates": approved,
        "rejected": rejected,
        "knowledge_files_loaded": sorted(knowledge),
        "mode": "PAPER_ONLY",
    }
