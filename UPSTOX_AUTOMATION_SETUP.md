# Automatic Upstox NSE paper scanner

## What the scheduled workflow does
- GitHub Actions schedules the scanner on weekdays at 09:30 IST, then every 15 minutes through 15:30 IST.
- GitHub cron uses UTC; the workflow converts India session times to UTC.
- The scanner uses authenticated Upstox Historical Candle V3 intraday candles only.
- Only completed 1-minute candles are passed to the strategy engine.
- Strategy candidates are independently checked by the existing paper-only risk validator.
- Each run uploads `paper_trades.csv` and `paper_dashboard.md` as a GitHub Actions artifact.
- No real order endpoint is called; live-money trading remains blocked.

## One-time GitHub configuration required
In repository Settings -> Secrets and variables -> Actions, add:

### Repository secret
- `UPSTOX_ACCESS_TOKEN`: a currently valid Upstox access token. Never put this value in a committed file or repository variable.

### Repository variable
- `UPSTOX_INSTRUMENT_KEYS`: comma-separated, verified Upstox instrument_key values for the NSE instruments to scan, for example `NSE_EQ|INE...`. Obtain exact keys from Upstox's official BOD instruments JSON. Do not use trading symbols in place of instrument keys.

Upstox access tokens expire according to the broker's token policy. If the token expires, scheduled runs fail closed and the secret must be updated with a newly authorized token. This repository does not have a secure unattended OAuth re-authorization flow; do not attempt to work around that by storing API secrets in source code.

## Important limitations
This is a real-market-data signal scanner, not a fully automated simulated-fill portfolio yet. An approved candidate is not an executed paper trade. The dashboard deliberately does not fabricate fills, realized P&L, or net P&L. Persistent position lifecycle, stop/target fills, daily loss counters, and Upstox-specific fee reconciliation must be completed and tested before describing the output as a fully functioning paper portfolio.

Live-money order placement is intentionally disabled.
