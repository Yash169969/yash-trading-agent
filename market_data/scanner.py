from market_data.indicators import add_indicators
from strategies.trend_following import find_candidate as trend
from strategies.breakout import find_candidate as breakout
from strategies.momentum import find_candidate as momentum
from strategies.pullback import find_candidate as pullback
from strategies.reversal import find_candidate as reversal


def scan_symbol(symbol, candles):
    enriched = add_indicators(candles)
    candidates = []
    for strategy in (trend, breakout, momentum, pullback, reversal):
        candidate = strategy(enriched)
        if candidate:
            candidate["symbol"] = symbol
            candidates.append(candidate)
    return candidates
