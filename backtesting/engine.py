from __future__ import annotations
from dataclasses import dataclass, asdict
import pandas as pd

@dataclass
class BacktestConfig:
    initial_capital: float = 1000.0
    risk_per_trade: float = 10.0
    fee_per_order: float = 0.0
    slippage_per_share: float = 0.0
    max_trades: int = 3
    daily_loss_limit: float = 30.0

def run_stop_target_backtest(df: pd.DataFrame, config: BacktestConfig | None = None) -> dict:
    """
    Conservative one-position-at-a-time long-only stop/target simulation.
    Signal: close crosses above prior 20-bar high; stop = entry - 1 ATR;
    target = entry + 2 ATR. Entry is next bar open to reduce look-ahead bias.
    This is a research baseline, not a profitable strategy claim.
    """
    cfg = config or BacktestConfig()
    required = {"open", "high", "low", "close"}
    if not required.issubset(df.columns):
        raise ValueError(f"Required columns: {sorted(required)}")
    if len(df) < 25:
        return {"trades": [], "metrics": {"trade_count": 0, "net_pnl": 0.0}, "config": asdict(cfg)}
    x = df.copy()
    prev_close = x.close.shift(1)
    tr = pd.concat([(x.high-x.low), (x.high-prev_close).abs(), (x.low-prev_close).abs()], axis=1).max(axis=1)
    x["atr"] = tr.rolling(14).mean()
    x["prior_high"] = x.high.shift(1).rolling(20).max()
    cash, trades, daily_pnl, daily_count = cfg.initial_capital, [], {}, {}
    position = None
    for i in range(21, len(x)-1):
        row = x.iloc[i]
        day = str(x.index[i].date()) if hasattr(x.index[i], "date") else str(x.index[i])[:10]
        if position:
            nxt = x.iloc[i]
            exit_price, reason = None, None
            if nxt.low <= position["stop"]:
                exit_price, reason = position["stop"], "stop"
            elif nxt.high >= position["target"]:
                exit_price, reason = position["target"], "target"
            if exit_price is not None:
                pnl = (exit_price-position["entry"])*position["qty"] - 2*cfg.fee_per_order - 2*cfg.slippage_per_share*position["qty"]
                trades.append({**position, "exit": float(exit_price), "reason": reason, "pnl": float(pnl), "date": day})
                cash += pnl
                daily_pnl[day] = daily_pnl.get(day, 0.0) + pnl
                daily_count[day] = daily_count.get(day, 0) + 1
                position = None
        if position is None and pd.notna(row.atr) and row.close > row.prior_high:
            next_open = float(x.iloc[i+1].open)
            atr = float(row.atr)
            if atr <= 0: continue
            risk_share = atr
            qty = int(min(cfg.risk_per_trade // risk_share, cash // next_open))
            if qty > 0 and daily_count.get(day, 0) < cfg.max_trades and daily_pnl.get(day, 0) > -cfg.daily_loss_limit:
                position = {"entry": next_open, "stop": next_open-atr, "target": next_open+2*atr, "qty": qty, "entry_index": i+1}
    pnls = [t["pnl"] for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    cumulative = 0.0
    peak = 0.0
    max_drawdown = 0.0
    for value in pnls:
        cumulative += value
        peak = max(peak, cumulative)
        max_drawdown = min(max_drawdown, cumulative - peak)
    metrics = {
        "trade_count": len(trades), "net_pnl": round(sum(pnls), 2),
        "ending_cash": round(cash, 2), "win_rate_pct": round(100*len(wins)/len(pnls), 2) if pnls else 0.0,
        "profit_factor": round(sum(wins)/abs(sum(losses)), 3) if losses else (None if wins else 0.0),
        "max_drawdown_trade_pnl": round(max_drawdown, 2)
    }
    return {"trades": trades, "metrics": metrics, "config": asdict(cfg)}
