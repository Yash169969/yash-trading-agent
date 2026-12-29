# SMC / ICT concepts: objective definitions and testability

Common SMC/ICT vocabulary includes BOS, CHOCH, order block, fair value gap (FVG), liquidity sweep, premium/discount, dealing range and displacement. These labels can organize a chart, but definitions vary across educators. Write your own exact rulebook before testing.

An FVG is commonly described as a three-candle imbalance where candle 1's high does not overlap candle 3's low (bullish case), or candle 1's low does not overlap candle 3's high (bearish case). An order block is often the last opposing candle before a strong displacement; there is no universal rule for its boundaries. Premium/discount divides a selected dealing range around its midpoint.

A disciplined test asks: does adding this feature improve expectancy after costs versus a simpler price-action baseline? Compare FVG touch, midpoint touch, full fill, and no-FVG control. Beware of flexible definitions and selective chart examples.

## Research questions
- What exact rule would make this concept observable?
- What is the baseline strategy without this concept?
- Does the concept improve net expectancy out of sample?
- Does it behave differently by regime, instrument, timeframe and session?
- What is the maximum adverse excursion and worst realistic execution scenario?
