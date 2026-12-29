from __future__ import annotations
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

class PaperLedger:
    """SQLite ledger for local paper trades; no broker connection."""
    def __init__(self, path: str = "data/paper_trading.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT NOT NULL,
                side TEXT NOT NULL, quantity INTEGER NOT NULL,
                entry REAL NOT NULL, stop REAL NOT NULL, target REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN', exit REAL, pnl REAL,
                created_at TEXT NOT NULL, closed_at TEXT)""")

    def _connect(self):
        return sqlite3.connect(self.path)

    def open_trade(self, symbol, side, quantity, entry, stop, target):
        if side not in {"BUY"}: raise ValueError("Only long-only BUY paper trades are enabled")
        if int(quantity) <= 0 or not (float(stop) < float(entry) < float(target)):
            raise ValueError("Invalid quantity or price levels")
        with self._connect() as con:
            cur = con.execute("INSERT INTO trades(symbol,side,quantity,entry,stop,target,created_at) VALUES(?,?,?,?,?,?,?)",
                (symbol.upper(), side, int(quantity), float(entry), float(stop), float(target), datetime.now(timezone.utc).isoformat()))
            return cur.lastrowid

    def close_trade(self, trade_id, exit_price):
        with self._connect() as con:
            row = con.execute("SELECT quantity,entry,status FROM trades WHERE id=?", (trade_id,)).fetchone()
            if not row: raise KeyError("Trade not found")
            qty, entry, status = row
            if status != "OPEN": raise ValueError("Trade is already closed")
            pnl = (float(exit_price)-entry)*qty
            con.execute("UPDATE trades SET status='CLOSED',exit=?,pnl=?,closed_at=? WHERE id=?",
                (float(exit_price), pnl, datetime.now(timezone.utc).isoformat(), trade_id))
            return round(pnl, 2)

    def list_trades(self):
        with self._connect() as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute("SELECT * FROM trades ORDER BY id DESC")]

    def daily_realized_pnl(self, date_utc=None):
        date_utc = date_utc or datetime.now(timezone.utc).date().isoformat()
        with self._connect() as con:
            row = con.execute("SELECT COALESCE(SUM(pnl),0) FROM trades WHERE status='CLOSED' AND substr(closed_at,1,10)=?", (date_utc,)).fetchone()
            return float(row[0])
