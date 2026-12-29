# Research methodology and data integrity

## Why this is not a live market report
No live market-data connector or timestamped exchange feed was connected during creation. Therefore this package does not publish current prices, market breadth, FII/DII flows, open interest, option-chain changes, support/resistance levels for today's session, or strategy performance statistics. Such values would be misleading if guessed.

## How to turn this into a real market research report
1. Choose instruments (e.g. NIFTY 50 constituents, NIFTY futures, a defined liquid stock universe).
2. Choose the venue and data vendor; record whether OHLCV is exchange, broker, consolidated or derived.
3. Record timestamp, timezone, adjustment method, sampling interval and missing-data policy.
4. Import corporate actions, expiry calendars, trading holidays, special sessions and contract specifications.
5. Compute trend, realized volatility, ATR, relative volume, breadth, gaps, VWAP, profile and derivatives features from raw data.
6. Attribute macro/event data to primary sources: RBI, MOSPI, NSE, BSE, SEBI, company filings and official exchange circulars.
7. For every strategy, freeze the rules before testing; include costs and execution constraints.
8. Publish data cut-off, methodology, assumptions, limitations and source URLs beside each result.

## Recommended primary-source checklist
- NSE and BSE: exchange notices, contract specifications, market data and trading calendars.
- SEBI: regulatory circulars and investor risk disclosures.
- RBI: monetary policy, rates, liquidity and financial stability material.
- MOSPI: CPI, IIP and GDP releases.
- Company investor relations and exchange filings: earnings, corporate actions and disclosures.
- Broker contract notes: actual transaction costs for the user's account.
- Data vendor documentation: adjustment policy, timestamp conventions, survivorship and corrections.

## Statistical safeguards
- Avoid look-ahead bias, survivorship bias, data snooping, selection bias and repainting indicators.
- Use chronological holdouts and walk-forward tests.
- Include delisted securities where the strategy universe requires them.
- Model slippage and market impact as functions of spread, volatility, participation and liquidity.
- Report gross and net results separately.
- Preserve losing strategies and failed parameter trials in the experiment log.
- Do not describe a strategy as validated based only on illustrative examples.
