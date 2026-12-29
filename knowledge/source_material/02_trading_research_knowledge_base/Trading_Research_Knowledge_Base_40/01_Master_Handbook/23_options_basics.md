# Options: payoff, Greeks and volatility

Call value depends on underlying price, strike, time, implied volatility, rates and dividends. Delta approximates sensitivity to underlying price; gamma is delta's sensitivity; theta is time decay; vega is sensitivity to implied volatility. Greeks are local approximations and change as market conditions change.

Long options can lose premium through time decay and volatility contraction even when direction is partly correct. Short options collect premium but assume convex tail risk; defined-risk spreads cap maximum loss only if legs execute as intended. Evaluate payoff at expiry and before expiry, including volatility changes and transaction costs.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
