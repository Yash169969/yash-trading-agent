# Risk management: survival before optimisation

Risk per trade is the planned loss if the stop is hit, not the amount of margin used. Define account equity, risk fraction, stop distance, instrument point value, lot size, fees, slippage and gap risk before entry.

A common educational starting point for testing is a small fixed fractional risk, such as 0.25%–1% of equity per trade; this is not a universal recommendation. A sequence of losses compounds. At 1% risk, ten consecutive full losses reduce equity by about 9.6%; at 2%, about 18.3%.

Set a daily loss limit, weekly review threshold, maximum correlated exposure and a rule for stopping after execution errors. Never widen a stop simply to avoid booking a loss.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
