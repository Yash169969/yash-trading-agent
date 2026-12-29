from .common import make_candidate

def find_candidate(df):
    if len(df) < 25:
        return None
    recent = df[-21:-1]
    level = max(x["high"] for x in recent)
    last = df[-1]
    avg_vol = sum(x["volume"] for x in recent) / len(recent)
    if last["close"] > level and last["volume"] > 1.5 * avg_vol:
        entry = last["close"]
        stop = min(last["low"], level) - 0.001 * entry
        risk = entry - stop
        return make_candidate("breakout", "BUY", entry, stop, entry + 2*risk,
                              "Close above prior 20-candle high with relative-volume confirmation.")
    return None
