REQUIRED = ("open", "high", "low", "close", "volume")


def valid_candles(candles, minimum=2):
    if not isinstance(candles, list) or len(candles) < minimum:
        return False
    for c in candles:
        if not isinstance(c, dict) or any(k not in c for k in REQUIRED):
            return False
        try:
            o, h, low, close, volume = (float(c[k]) for k in REQUIRED)
        except (TypeError, ValueError):
            return False
        if min(o, h, low, close, volume) < 0 or min(o, h, low, close) <= 0:
            return False
        if h < max(o, close, low) or low > min(o, close):
            return False
    return True


def make_candidate(strategy, side, entry, stop, target, reason):
    entry, stop, target = float(entry), float(stop), float(target)
    if entry <= 0 or side not in ("BUY", "SELL"):
        return None
    if side == "BUY" and not stop < entry < target:
        return None
    if side == "SELL" and not target < entry < stop:
        return None
    risk, reward = abs(entry - stop), abs(target - entry)
    if risk <= 0 or reward <= 0:
        return None
    return {
        "strategy": strategy, "signal": side,
        "entry": round(entry, 4), "stop_loss": round(stop, 4),
        "target": round(target, 4), "risk_reward": round(reward / risk, 2),
        "reason": reason, "mode": "PAPER_ONLY"
    }
