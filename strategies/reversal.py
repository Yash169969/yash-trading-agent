from .common import make_candidate

def find_candidate(df):
    if len(df) < 20:
        return None
    a, b = df[-2], df[-1]
    bullish_engulf = (a["close"] < a["open"] and b["close"] > b["open"]
                      and b["open"] <= a["close"] and b["close"] >= a["open"])
    if bullish_engulf and b["rsi14"] is not None and b["rsi14"] < 45:
        entry = b["close"]
        stop = b["low"]
        if stop >= entry:
            stop = entry * 0.99
        return make_candidate("reversal", "BUY", entry, stop,
                              entry + 2*(entry-stop),
                              "Bullish engulfing after weaker momentum; confirmation remains required.")
    return None
