# Strategy design: rules, filters and trade lifecycle

Write a strategy as a decision tree: universe → regime filter → setup → trigger → order type → stop → target/trailing rule → time exit → risk limits → no-trade conditions. If a rule cannot be coded or independently observed, it is probably too subjective for reliable testing.

Start with a simple baseline. Add one filter at a time and compare out-of-sample net expectancy and drawdown. A filter that improves win rate but destroys trade count or average win may be harmful.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
