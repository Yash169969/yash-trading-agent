"""Chronological backtesting engine with zero look-ahead bias, NSE costs, and walk-forward validation."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any
import math
import numpy as np
import pandas as pd

from agent.technical_library import compute_all_indicators
from market_data.nse_calendar import estimate_intraday_costs, NSECostSchedule


@dataclass
class AdvancedBacktestConfig:
    initial_capital: float = 10000.0
    risk_per_trade_pct: float = 1.0
    max_trades_per_day: int = 3
    daily_loss_limit_pct: float = 3.0
    slippage_pct: float = 0.0005
    reward_to_risk: float = 2.0
    atr_stop_mult: float = 1.2
    use_trailing_stop: bool = False
    strategy_name: str = "ema_vwap_breakout"


def _compute_metrics(trades: list[dict[str, Any]], initial_capital: float, equity_curve: list[float]) -> dict[str, Any]:
    pnls = [float(t["net_pnl"]) for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    win_rate = (len(wins) / len(pnls) * 100.0) if pnls else 0.0
    avg_win = (gross_profit / len(wins)) if wins else 0.0
    avg_loss = (-gross_loss / len(losses)) if losses else 0.0
    expectancy = ((len(wins) / len(pnls)) * avg_win + (len(losses) / len(pnls)) * avg_loss) if pnls else 0.0
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (None if wins else 0.0)

    peak = initial_capital
    max_dd = 0.0
    for eq in equity_curve:
        peak = max(peak, eq)
        max_dd = max(max_dd, peak - eq)
    max_dd_pct = (max_dd / peak * 100.0) if peak > 0 else 0.0

    max_consec_losses = cur_consec = 0
    for p in pnls:
        if p < 0:
            cur_consec += 1
            max_consec_losses = max(max_consec_losses, cur_consec)
        else:
            cur_consec = 0

    returns = np.diff(equity_curve) / np.maximum(np.array(equity_curve[:-1]), 1e-9) if len(equity_curve) >= 2 else np.array([])
    mean_r = float(np.mean(returns)) if len(returns) else 0.0
    std_r = float(np.std(returns, ddof=1)) if len(returns) > 1 else 0.0
    downside = returns[returns < 0]
    down_std = float(np.std(downside, ddof=1)) if len(downside) > 1 else 0.0
    sharpe = (mean_r / std_r * math.sqrt(252)) if std_r > 0 else 0.0
    sortino = (mean_r / down_std * math.sqrt(252)) if down_std > 0 else 0.0

    monthly: dict[str, float] = {}
    for t in trades:
        m = str(t["exit_time"])[:7]
        monthly[m] = round(monthly.get(m, 0.0) + float(t["net_pnl"]), 2)

    return {
        "total_trades": len(trades),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "win_rate_pct": round(win_rate, 2),
        "net_pnl": round(sum(pnls), 2),
        "ending_capital": round(equity_curve[-1] if equity_curve else initial_capital, 2),
        "total_charges": round(sum(float(t["charges"]) for t in trades), 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 3) if profit_factor is not None else None,
        "expectancy_per_trade": round(expectancy, 2),
        "max_drawdown": round(max_dd, 2),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "max_consecutive_losses": max_consec_losses,
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "monthly_pnl": monthly,
    }


def run_advanced_backtest(
    df: pd.DataFrame,
    config: AdvancedBacktestConfig | None = None,
    cost_schedule: NSECostSchedule | None = None,
) -> dict[str, Any]:
    """Chronological long-only backtest: signal on closed bar i, fill on bar i+1 open."""
    cfg = config or AdvancedBacktestConfig()
    schedule = cost_schedule or NSECostSchedule()
    if len(df) < 30:
        return {"trades": [], "equity_curve": [cfg.initial_capital], "metrics": _compute_metrics([], cfg.initial_capital, [cfg.initial_capital]), "config": asdict(cfg)}

    x = compute_all_indicators(df)
    equity = cfg.initial_capital
    equity_curve = [equity]
    trades: list[dict[str, Any]] = []
    daily_pnl: dict[str, float] = {}
    daily_count: dict[str, int] = {}
    pos: dict[str, Any] | None = None

    for i in range(21, len(x) - 1):
        row = x.iloc[i]
        nxt = x.iloc[i + 1]
        day = str(x.index[i])[:10]

        if pos is not None:
            bar_low = float(row["low"])
            bar_high = float(row["high"])
            exit_price = None
            reason = None
            if cfg.use_trailing_stop and pd.notna(row["atr14"]):
                trail = float(row["close"]) - cfg.atr_stop_mult * float(row["atr14"])
                pos["stop"] = max(pos["stop"], trail)
            if bar_low <= pos["stop"]:
                exit_price = pos["stop"] * (1.0 - cfg.slippage_pct)
                reason = "stop_loss"
            elif bar_high >= pos["target"]:
                exit_price = pos["target"] * (1.0 - cfg.slippage_pct)
                reason = "target"

            if exit_price is not None:
                gross = (exit_price - pos["entry"]) * pos["qty"]
                charges = estimate_intraday_costs(pos["entry"], exit_price, pos["qty"], schedule)["total_charges"]
                net = gross - charges
                equity += net
                trades.append(
                    {
                        **pos,
                        "exit_time": str(x.index[i]),
                        "exit_price": round(exit_price, 4),
                        "exit_reason": reason,
                        "gross_pnl": round(gross, 2),
                        "charges": round(charges, 2),
                        "net_pnl": round(net, 2),
                    }
                )
                daily_pnl[day] = daily_pnl.get(day, 0.0) + net
                daily_count[day] = daily_count.get(day, 0) + 1
                equity_curve.append(round(equity, 2))
                pos = None

        if pos is None and pd.notna(row["atr14"]) and pd.notna(row["dc_upper"]):
            signal = (
                float(row["close"]) > float(row["dc_upper"])
                or (float(row["ema9"]) > float(row["ema21"]) and float(row["close"]) > float(row["vwap"]) and 50 <= float(row["rsi14"]) <= 70)
            )
            if signal and daily_count.get(day, 0) < cfg.max_trades_per_day and daily_pnl.get(day, 0.0) > -(equity * cfg.daily_loss_limit_pct / 100.0):
                entry = float(nxt["open"]) * (1.0 + cfg.slippage_pct)
                atr_v = float(row["atr14"])
                if atr_v <= 0:
                    continue
                stop = entry - cfg.atr_stop_mult * atr_v
                target = entry + cfg.reward_to_risk * (entry - stop)
                risk_budget = equity * (cfg.risk_per_trade_pct / 100.0)
                qty = int(min(risk_budget // (entry - stop), equity // entry))
                if qty >= 1:
                    pos = {
                        "strategy": cfg.strategy_name,
                        "entry_time": str(x.index[i + 1]),
                        "entry": round(entry, 4),
                        "stop": round(stop, 4),
                        "target": round(target, 4),
                        "qty": qty,
                    }

    return {
        "trades": trades,
        "equity_curve": equity_curve,
        "metrics": _compute_metrics(trades, cfg.initial_capital, equity_curve),
        "config": asdict(cfg),
        "look_ahead_bias": False,
        "disclaimer": "Historical simulation only; past performance does not guarantee future results.",
    }


def walk_forward_validation(
    df: pd.DataFrame,
    splits: int = 3,
    train_ratio: float = 0.7,
    config: AdvancedBacktestConfig | None = None,
) -> dict[str, Any]:
    """Run rolling in-sample / out-of-sample walk-forward evaluation."""
    if splits < 1 or len(df) < 60:
        return {"windows": [], "note": "Need at least 60 bars for walk-forward validation."}
    win_len = len(df) // splits
    windows = []
    for k in range(splits):
        start = k * win_len
        end = start + win_len if k < splits - 1 else len(df)
        chunk = df.iloc[start:end]
        if len(chunk) < 35:
            continue
        cut = int(len(chunk) * train_ratio)
        ins = run_advanced_backtest(chunk.iloc[:cut], config)
        oos = run_advanced_backtest(chunk.iloc[cut:], config)
        windows.append(
            {
                "window": k + 1,
                "in_sample_trades": ins["metrics"]["total_trades"],
                "in_sample_net_pnl": ins["metrics"]["net_pnl"],
                "out_of_sample_trades": oos["metrics"]["total_trades"],
                "out_of_sample_net_pnl": oos["metrics"]["net_pnl"],
                "out_of_sample_win_rate_pct": oos["metrics"]["win_rate_pct"],
            }
        )
    return {"splits": splits, "train_ratio": train_ratio, "windows": windows}
