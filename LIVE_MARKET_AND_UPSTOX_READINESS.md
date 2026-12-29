# Live Market and Upstox Readiness

## Current state
This ZIP is GitHub-ready as an integrated **research and paper-trading** project. It is not a production live execution bot.

The current Upstox adapter provides OAuth URL/request-spec helpers, historical/quote request specifications, and an unconditional live-order safety guard. It does not yet perform authenticated HTTP/WebSocket market-data streaming or place orders. The main decision pipeline deliberately rejects `paper_only: false`.

## What remains before real-market data analysis
1. Confirm the current Upstox API version, market-data feed protocol and account permissions against Upstox's official documentation.
2. Implement OAuth callback and secure token storage/refresh; never put credentials or access tokens in GitHub files or logs.
3. Implement read-only market-data retrieval/streaming, reconnects, heartbeat and stale-data rejection.
4. Map NSE symbols to verified Upstox instrument keys.
5. Normalize timestamps to Asia/Kolkata and validate candle completeness, duplicates and market sessions.
6. Run the existing analysis pipeline on broker-sourced candles with a visible data timestamp and source label.
7. Test paper trading with persistent daily loss/trade counters and broker-independent reconciliation.

## What remains before any live order execution
Live order execution is deliberately not implemented. Before considering it, separately design and test:
- order preview and explicit human confirmation;
- idempotency keys and duplicate-order prevention;
- order lifecycle state machine and partial fills;
- broker-side stop/exit handling and position reconciliation;
- hard capital, quantity, exposure and daily-loss caps;
- persistent kill switch and recovery after restart;
- exchange/broker compliance and current API permissions;
- controlled rollout only after extensive paper-forward validation.

Do not remove the safety guard or enable live orders as a shortcut. A market-data connection is not the same thing as a validated trading strategy, and a backtest is not proof of future profitability.
