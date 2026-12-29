# Trade journal, review and improvement loop

Record every eligible signal, including skipped trades, to reduce selection bias. Fields: timestamp, symbol, venue, setup, regime, timeframe, entry, stop, target, quantity, fees, slippage, exit, net P&L, R, MAE, MFE, screenshots, rule adherence and notes.

Weekly review: group by setup, regime, time of day, direction, volatility and execution error. Do not change a rule after one loss. Require a predeclared minimum sample and an improvement hypothesis. Separate market edge from execution edge.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
