from .common import make_candidate

def find_candidate(df):
    if len(df) < 25:
        return None
    last, prev = df[-1], df[-2]
    if (last["ema9"] > last["ema21"] and prev["close"] <= prev["ema9"]
        and last["close"] > last["ema9"] and last["close"] > last["open"]):
        entry = last["close"]
        stop = min(last["low"], prev["low"])
        if stop >= entry:
            stop = entry * 0.99
        return make_candidate("pullback", "BUY", entry, stop,
                              entry + 2*(entry-stop),
                              "Potential pullback reclaim in an EMA-defined uptrend.")
    return None
