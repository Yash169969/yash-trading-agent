# Order flow, volume, delta and footprint interpretation

Order flow attempts to infer aggressive buying/selling and passive absorption from executed trades and order-book data. Volume alone is not direction: every transaction has both a buyer and seller. Bid/ask delta estimates which side initiated trades, but classification can be imperfect and varies by feed.

Look for context: high volume with little price progress may indicate absorption or two-sided trade; high volume with strong range expansion may indicate initiative activity. A footprint imbalance is a local statistic, not a guarantee of continuation. Compare with session VWAP, prior value area and structural levels.

Spot equities, futures and CFDs have different volume quality. Exchange-traded futures volume is centralized; many spot FX/CFD feeds are fragmented or broker-specific. Never compare volume metrics across incompatible feeds as if they were equivalent.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
