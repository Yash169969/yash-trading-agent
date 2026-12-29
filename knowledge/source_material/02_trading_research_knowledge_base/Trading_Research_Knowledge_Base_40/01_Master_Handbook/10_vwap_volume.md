# Volume, VWAP and market profile

VWAP = sum(price × volume) / sum(volume), calculated over a chosen session or anchor. It is a benchmark, not a standalone buy/sell signal. Price above VWAP can indicate intraday strength; repeated rejection at VWAP can indicate resistance, but context matters.

Volume profile displays traded volume by price. High-volume nodes often indicate accepted value; low-volume nodes can act as fast-travel areas. POC is the price with greatest volume in the selected profile. Results depend on session definition, data source and bin size.

Test VWAP reversion only in balanced conditions; test VWAP pullbacks in directional sessions. Avoid mixing anchored and session VWAP without labeling them.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
