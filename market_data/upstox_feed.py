"""Normalize authenticated Upstox V3 intraday candles for the strategy engine."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def normalize_candles(payload: dict[str, Any]) -> list[dict[str, float | str]]:
    if not isinstance(payload, dict) or payload.get("status") != "success":
        raise ValueError("Upstox did not return a successful candle response.")
    raw = (payload.get("data") or {}).get("candles")
    if not isinstance(raw, list):
        raise ValueError("Upstox response is missing data.candles.")

    rows = []
    seen = set()
    for candle in raw:
        if not isinstance(candle, (list, tuple)) or len(candle) < 6:
            continue
        try:
            stamp = datetime.fromisoformat(str(candle[0])).astimezone(IST)
            open_price, high, low, close, volume = (
                float(candle[i]) for i in range(1, 6)
            )
        except (TypeError, ValueError, IndexError):
            continue
        if min(open_price, high, low, close) <= 0 or volume < 0:
            continue
        if high < max(open_price, low, close) or low > min(open_price, high, close):
            continue
        key = stamp.isoformat()
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "timestamp": key,
            "open": open_price,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        })
    rows.sort(key=lambda row: row["timestamp"])
    return rows


def completed_candles(
    candles: list[dict[str, Any]], now: datetime, interval_minutes: int = 1
) -> list[dict[str, Any]]:
    """Drop the currently-forming candle so indicators use completed bars only."""
    local_now = now.astimezone(IST)
    cutoff = local_now.timestamp() - interval_minutes * 60
    return [
        row for row in candles
        if datetime.fromisoformat(str(row["timestamp"])).timestamp() <= cutoff
    ]
