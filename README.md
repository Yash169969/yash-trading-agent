# NSE AI Intraday Trading Agent — Integrated Knowledge Edition

This repository combines the existing Python NSE intraday paper-trading research engine with the supplied YouTube transcripts and trading research archive.

## Integrated source material
- 29 supplied YouTube transcript files preserved in `knowledge/source_material/`.
- 40 unique-video research cards.
- 30-chapter trading handbook, schematic charts, research templates and methodology.
- A searchable local source index generated at `knowledge/source_material_index.json`.
- The original 40-strategy research engine, technical analysis modules, risk manager, backtesting modules and paper ledger are preserved.

Build or rebuild the source index:
```bash
python tools/build_source_index.py
```

Search the supplied transcripts and research notes:
```bash
python tools/search_trading_knowledge.py "liquidity sweep"
```

Search results identify the source file and, where available, the original YouTube video ID/URL. The search tool retrieves evidence; it does not train an AI model or automatically convert a transcript into production strategy code.

## Run locally
Python 3.10+ is recommended.
```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

## Market-data and broker status — read carefully
- The current executable pipeline is **PAPER_ONLY**.
- The Upstox adapter currently builds documented-style request specifications and includes a hard guard against order placement. It is not yet a complete authenticated live market-data/WebSocket client.
- The repository does not currently submit real broker orders.
- To analyse actual live market data, a read-only Upstox data integration, OAuth/token handling, instrument-key mapping, feed freshness checks and reconnect logic must be implemented and tested.
- A broker connection must never be treated as proof that a strategy is profitable.
- Do not change `paper_only` or bypass the order guard. Live order execution is intentionally not included in this package.

## Strategy-validation requirements
A strategy is not validated merely because it exists in code or appears in a video. Require:
1. Point-in-time historical data and a frozen rule definition.
2. Realistic brokerage, taxes, spread, slippage and fill assumptions.
3. Chronological holdout and walk-forward testing.
4. Independent reproducibility and paper-forward testing.
5. Persistent daily risk controls and an emergency kill switch before any live execution is considered.

## Safety defaults
- Virtual starting capital: ₹1,000.
- Maximum planned risk per trade: ₹10.
- Maximum daily loss: ₹30.
- Maximum trades/day: 3.
- Maximum consecutive losses: 2.
- Long-only; no F&O; paper-only.
- No real order placement.

The included transcripts and handbook are educational source material. The handbook explicitly distinguishes original research notes from verbatim transcripts, and its market snapshot is dated 29 December 2026. Nothing in this repository establishes a profitable edge or guarantees future returns.
