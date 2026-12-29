# Position sizing and risk formulae

For a cash equity position: quantity = floor(risk budget / (entry − stop + estimated per-share costs)). For futures/options, include contract multiplier and lot size: contracts = floor(risk budget / (stop points × point value + estimated costs per contract)). Round down to permitted lot size.

Risk budget = account equity × risk fraction. Example: equity ₹200,000 and risk 0.5% gives ₹1,000 planned risk. If entry-stop distance is ₹5/share and estimated costs/slippage ₹0.20/share, quantity = floor(1000/5.20) = 192 shares. If the permitted lot or liquidity constraints prevent that size, reduce or skip.

This calculation does not guarantee the loss is capped: gaps, circuit limits, liquidity and execution failure can exceed the planned stop.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
