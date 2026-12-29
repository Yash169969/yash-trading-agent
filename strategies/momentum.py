from .common import make_candidate

def find_candidate(df):
    if len(df) < 20:
        return None
    last, prev = df[-1], df[-2]
    if (last["close"] > prev["close"] and last["ema9"] > last["ema21"]
        and last["rsi14"] is not None and 55 <= last["rsi14"] <= 70):
        entry = last["close"]
        stop = min(last["low"], prev["low"])
        if stop >= entry:
            stop = entry * 0.99
        return make_candidate("momentum", "BUY", entry, stop,
                              entry + 2*(entry-stop),
                              "Positive candle follow-through with EMA and RSI momentum confirmation.")
    return None
