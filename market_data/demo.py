def make_demo_candles(count=60):
    """Synthetic wiring-test candles. Never represent real market data."""
    candles = []
    previous = 100.0
    for i in range(count):
        close = 100.0 + i * 0.25 + (0.12 if i % 2 == 0 else -0.05)
        open_price = previous
        candles.append({
            "open": round(open_price, 2),
            "high": round(max(open_price, close) + 0.15, 2),
            "low": round(min(open_price, close) - 0.15, 2),
            "close": round(close, 2),
            "volume": 1800 if i == count - 1 else 1000,
        })
        previous = close
    return candles
