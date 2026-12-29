from .common import make_candidate

def find_candidate(df):
    if len(df) < 30:
        return None
    x = df[-1]
    if x["ema9"] > x["ema21"] and x["close"] > x["vwap"] and x["rsi14"] is not None and 50 <= x["rsi14"] <= 68:
        entry = x["close"]
        stop = entry - max(entry * 0.0107, 0.01)
        target = entry + 2 * (entry - stop)
        return make_candidate("trend_following", "BUY", entry, stop, target,
                              "EMA9 above EMA21, close above VWAP, RSI in configured trend zone.")
    return None
