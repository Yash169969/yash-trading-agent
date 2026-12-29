# Angel One Trading 2 — Consolidated Research & Paper-Trading Build

## What this is
A Python research and paper-trading project. It does **not** connect to Angel One or any broker and cannot place live orders. Signals are hypotheses, not recommendations or profit guarantees.

## Included
- Existing Milestones 1–9 project modules, tests, docs and GitHub Actions workflow.
- Deterministic OHLCV feature layer: ATR, EMA, RSI, relative volume, VWAP and prior range levels.
- Candlestick geometry and selected two-candle recognizers.
- Market regime summary and explainable paper-only setup scoring.
- Versioned JSON rule catalog with 180+ reference rules across 12 domains.
- Unit tests for the new research layer.

## Install
Python 3.10+ recommended:
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

## Data format
CSV input must contain `open,high,low,close,volume`; timestamps should be sorted and unique. Use completed candles only. The included demo uses synthetic data.

## Important limitations
- The JSON catalog is an educational rule reference, not 200 independently validated profitable patterns per domain.
- Pattern names are not automatic trade signals. Context, liquidity, costs, slippage, and out-of-sample tests matter.
- The legacy backtest is a research baseline; inspect its assumptions before relying on metrics.
- No live execution, broker API keys, or automatic order routing are included.
- Validate with clean historical data, walk-forward testing, paper trading, and independent review before considering any real capital.


## Trading-engine integration test

A second GitHub Actions workflow, `Trading Engine Integration Test`, now runs the automated unit tests and then executes `tools/run_intelligence_demo.py` against the bundled 80-candle OHLCV sample in `examples/engine_test_ohlcv.csv`. It prints indicator/market analysis and the paper-only setup evaluation. The decision engine is configured to remain paper-only and does not send broker orders. This is a software integration check, not evidence of strategy profitability or live-market readiness.
