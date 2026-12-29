from __future__ import annotations
from pathlib import Path
import pandas as pd

ALIASES = {"date": "timestamp", "datetime": "timestamp", "time": "timestamp",
           "vol": "volume", "o": "open", "h": "high", "l": "low", "c": "close"}

def load_ohlcv_csv(path: str | Path) -> pd.DataFrame:
    """Load user-supplied historical candles. Expected columns: timestamp, OHLCV."""
    df = pd.read_csv(path)
    df.columns = [ALIASES.get(c.strip().lower(), c.strip().lower()) for c in df.columns]
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing columns: {sorted(missing)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="raise")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="raise")
    df = df.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
    if df.empty:
        raise ValueError("No rows found in CSV")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid OHLC data: high check failed")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Invalid OHLC data: low check failed")
    return df
