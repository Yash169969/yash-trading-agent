# Intraday trading: session structure and execution

Intraday markets have distinct liquidity and volatility regimes. In Indian cash markets, the regular equity session is generally 09:15–15:30 IST; verify exchange notices and special sessions. Opening minutes can be volatile due to overnight repricing; lunch hours can be quieter; the close can see position adjustment and benchmark flows. These are tendencies, not rules.

Build a session plan: overnight context, gap size, prior day high/low, opening range, VWAP, key event calendar, maximum daily loss and no-trade conditions. An opening-range breakout should specify range window, breakout confirmation, stop, retest rule and time cutoff.

Do not trade every session. A valid no-trade day is part of the system. Avoid carrying an intraday stop wider than your pre-calculated risk.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
