"""Scheduled NSE paper-signal scanner using authenticated Upstox candles only."""
from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from agent.decision_engine import evaluate_symbol
from brokers.upstox_adapter import UpstoxAdapter
from market_data.upstox_feed import completed_candles, normalize_candles

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
IST = ZoneInfo("Asia/Kolkata")
CSV_FILE = BASE_DIR / "paper_trades.csv"
REPORT_FILE = BASE_DIR / "paper_dashboard.md"


def load_config():
    defaults = {
        "starting_capital": 1000.0,
        "max_risk_per_trade": 10.0,
        "max_daily_loss": 30.0,
        "max_trades_per_day": 3,
        "max_consecutive_losses": 2,
        "allow_short_selling": False,
        "paper_only": True,
        "minimum_reward_to_risk": 2.0,
        "minimum_setup_score": 5,
    }
    if CONFIG_FILE.exists():
        with CONFIG_FILE.open("r", encoding="utf-8") as handle:
            supplied = json.load(handle)
        if isinstance(supplied, dict):
            defaults.update({key: supplied[key] for key in defaults if key in supplied})
    return defaults


def configured_instruments() -> list[str]:
    raw = os.getenv("UPSTOX_INSTRUMENT_KEYS", "")
    keys = list(dict.fromkeys(item.strip() for item in raw.split(",") if item.strip()))
    if not keys:
        raise RuntimeError(
            "Missing UPSTOX_INSTRUMENT_KEYS. Add a comma-separated list of verified "
            "Upstox NSE instrument_key values as a GitHub Actions repository variable."
        )
    invalid = [key for key in keys if not key.startswith(("NSE_EQ|", "NSE_INDEX|"))]
    if invalid:
        raise RuntimeError("Only NSE_EQ and NSE_INDEX instrument keys are accepted.")
    return keys


def write_outputs(rows: list[dict], status: str, timestamp: str, source: str):
    columns = [
        "scan_time_ist", "data_source", "symbol", "strategy", "signal",
        "entry", "stop_loss", "target", "quantity", "planned_risk",
        "planned_reward", "decision", "reason",
    ]
    with CSV_FILE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    approved = [row for row in rows if row["decision"] == "APPROVED_PAPER_CANDIDATE"]
    rejected = [row for row in rows if row["decision"] == "REJECTED"]
    lines = [
        "# NSE paper-trading scan",
        "",
        f"- **Scan time (IST):** {timestamp}",
        f"- **Market data:** {source}",
        f"- **Status:** {status}",
        f"- **Approved paper candidates:** {len(approved)}",
        f"- **Rejected candidates:** {len(rejected)}",
        "",
        "## Approved candidates",
        "",
    ]
    if approved:
        lines += [
            "| Symbol | Strategy | Signal | Entry | Stop | Target | Qty | Planned risk |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for row in approved:
            lines.append(
                f"| {row['symbol']} | {row['strategy']} | {row['signal']} | "
                f"{row['entry']:.2f} | {row['stop_loss']:.2f} | "
                f"{row['target']:.2f} | {row['quantity']} | "
                f"₹{row['planned_risk']:.2f} |"
            )
    else:
        lines.append("No setup passed the current strategy and risk checks.")
    lines += [
        "",
        "## Execution and P&L status",
        "",
        "- This run is **paper-signal analysis only**. No broker order is submitted.",
        "- A candidate is not an executed trade or a guaranteed fill.",
        "- Realized P&L, brokerage, taxes and net P&L are not reported as zero-profit "
        "claims; they remain **not applicable until a persistent simulated-fill ledger "
        "is implemented and verified**.",
        "- Live-money order placement is disabled in code.",
        "",
        "## Rejected candidates",
        "",
    ]
    if rejected:
        for row in rejected:
            lines.append(f"- {row['symbol']} / {row['strategy']}: {row['reason']}")
    else:
        lines.append("None.")
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    now = datetime.now(IST)
    stamp = now.isoformat(timespec="seconds")
    config = load_config()
    if config.get("paper_only") is not True:
        raise RuntimeError("Safety stop: paper_only must remain true.")
    if now.weekday() >= 5:
        write_outputs([], "SKIPPED_NON_TRADING_WEEKDAY", stamp, "Upstox V3")
        print("Weekend: no NSE scan performed.")
        return 0
    if now.time() < time(9, 15):
        write_outputs([], "SKIPPED_BEFORE_NSE_OPEN", stamp, "Upstox V3")
        print("Before NSE continuous session: no scan performed.")
        return 0

    adapter = UpstoxAdapter()
    if adapter.is_token_expired():
        raise RuntimeError(
            "UPSTOX_ACCESS_TOKEN is missing or expired. Update the GitHub Actions "
            "secret with a valid Upstox access token."
        )

    instruments = configured_instruments()
    output_rows = []
    latest_seen = None
    for instrument_key in instruments:
        payload = adapter.get_intraday_candles(instrument_key, "minutes", 1)
        candles = completed_candles(normalize_candles(payload), now, 1)
        if len(candles) < 30:
            print(f"{instrument_key}: only {len(candles)} completed candles; waiting for 30.")
            continue

        last_stamp = datetime.fromisoformat(str(candles[-1]["timestamp"]))
        latest_seen = max(latest_seen, last_stamp) if latest_seen else last_stamp
        if time(9, 15) <= now.time() <= time(15, 30):
            age_seconds = (now - last_stamp).total_seconds()
            if age_seconds > 600:
                print(f"{instrument_key}: stale feed ({age_seconds:.0f}s); skipped.")
                continue

        result = evaluate_symbol(instrument_key.split("|", 1)[-1], candles, config)
        for candidate in result["approved_candidates"]:
            output_rows.append({
                "scan_time_ist": stamp,
                "data_source": "UPSTOX_V3_INTRADAY",
                "symbol": instrument_key.split("|", 1)[-1],
                "strategy": candidate.get("strategy", "unknown"),
                "signal": candidate["signal"],
                "entry": candidate["entry"],
                "stop_loss": candidate["stop_loss"],
                "target": candidate["target"],
                "quantity": candidate["quantity"],
                "planned_risk": candidate["planned_risk"],
                "planned_reward": candidate["planned_reward"],
                "decision": "APPROVED_PAPER_CANDIDATE",
                "reason": candidate.get("reason", ""),
            })
        for item in result["rejected"]:
            candidate = item.get("candidate", {})
            output_rows.append({
                "scan_time_ist": stamp,
                "data_source": "UPSTOX_V3_INTRADAY",
                "symbol": instrument_key.split("|", 1)[-1],
                "strategy": candidate.get("strategy", "unknown"),
                "signal": candidate.get("signal", ""),
                "entry": candidate.get("entry", 0),
                "stop_loss": candidate.get("stop_loss", 0),
                "target": candidate.get("target", 0),
                "quantity": 0,
                "planned_risk": 0,
                "planned_reward": 0,
                "decision": "REJECTED",
                "reason": item.get("reason", "Rejected by risk checks."),
            })

    if not latest_seen:
        status = "WAITING_FOR_VALID_UPSTOX_CANDLES"
        source = "Upstox V3 intraday (authenticated; no valid completed candles)"
    else:
        status = "SCAN_COMPLETE"
        source = f"Upstox V3 intraday; latest completed candle {latest_seen.isoformat()}"
    write_outputs(output_rows, status, stamp, source)
    print(f"Scan status: {status}")
    print(f"Instruments scanned: {len(instruments)}")
    print(f"Candidates/rejections recorded: {len(output_rows)}")
    print(f"Dashboard: {REPORT_FILE.name}")
    print("PAPER ONLY: no order endpoint was called.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        failure_time = datetime.now(IST).isoformat(timespec="seconds")
        try:
            write_outputs([], f"FAILED_CLOSED: {exc}", failure_time, "No verified market data")
        except Exception:
            pass
        print(f"TRADING SCAN FAILED CLOSED: {exc}", file=sys.stderr)
        raise
