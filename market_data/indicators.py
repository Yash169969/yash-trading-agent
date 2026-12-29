def add_indicators(candles):
    """Return a copied candle list with EMA, RSI and session VWAP fields."""
    rows = [dict(row) for row in candles]
    closes = [float(r["close"]) for r in rows]
    highs = [float(r["high"]) for r in rows]
    lows = [float(r["low"]) for r in rows]
    volumes = [float(r["volume"]) for r in rows]

    def ema(values, span):
        alpha = 2 / (span + 1)
        out, current = [], values[0]
        for value in values:
            current = alpha * value + (1 - alpha) * current
            out.append(current)
        return out

    e9, e21 = ema(closes, 9), ema(closes, 21)
    gains, losses = [], []
    for i, close in enumerate(closes):
        change = 0 if i == 0 else close - closes[i - 1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))
    rsi = []
    for i in range(len(closes)):
        if i < 14:
            rsi.append(None)
        else:
            avg_gain = sum(gains[i-13:i+1]) / 14
            avg_loss = sum(losses[i-13:i+1]) / 14
            rsi.append(100.0 if avg_loss == 0 and avg_gain > 0 else
                       50.0 if avg_loss == 0 else
                       100 - 100 / (1 + avg_gain / avg_loss))
    cumulative_pv = cumulative_volume = 0.0
    for i, row in enumerate(rows):
        typical = (highs[i] + lows[i] + closes[i]) / 3
        cumulative_pv += typical * volumes[i]
        cumulative_volume += volumes[i]
        row["ema9"] = e9[i]
        row["ema21"] = e21[i]
        row["rsi14"] = rsi[i]
        row["vwap"] = cumulative_pv / cumulative_volume if cumulative_volume else None
    return rows
