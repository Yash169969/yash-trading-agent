# Backtesting: build evidence without fooling yourself

A backtest is only as credible as its definitions and data. Freeze entry/exit rules before examining results. Use survivorship-bias-aware universes, adjusted data where appropriate, realistic fees, bid-ask spread, slippage, market impact and session rules. Avoid look-ahead bias and repainting indicators.

Split data chronologically: development, validation and untouched out-of-sample test. Walk-forward testing is preferable to repeatedly tuning on the same period. Report number of trades, expectancy, drawdown, profit factor, exposure, turnover, tail loss and performance by regime.

If many parameter combinations are tested, the best result is likely overstated. Keep a log of all experiments, not only winners. A strategy with too few trades is inconclusive.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
