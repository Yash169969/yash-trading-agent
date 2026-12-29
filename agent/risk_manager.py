"""Comprehensive risk-management gate with NSE costs, exposure caps, and kill switch."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from market_data.nse_calendar import estimate_intraday_costs, NSECostSchedule


@dataclass
class RiskLimits:
    starting_capital: float = 1000.0
    max_risk_per_trade_pct: float = 1.0     # 1% of capital
    max_risk_per_trade_abs: float = 10.0    # hard rupee cap (preserves project default)
    max_daily_loss: float = 30.0
    max_trades_per_day: int = 3
    max_concurrent_positions: int = 2
    max_consecutive_losses: int = 2
    max_drawdown_pct: float = 10.0
    min_reward_to_risk: float = 2.0
    allow_short_selling: bool = False
    slippage_pct_per_leg: float = 0.0005
    kill_switch_active: bool = False


@dataclass
class RiskState:
    daily_pnl: float = 0.0
    trades_today: int = 0
    open_positions: int = 0
    consecutive_losses: int = 0
    peak_equity: float = 1000.0
    current_equity: float = 1000.0
    seen_order_keys: set[str] = field(default_factory=set)


class RiskManager:
    """Enforces strict pre-trade risk controls before any paper-order approval."""

    def __init__(self, limits: RiskLimits | None = None, cost_schedule: NSECostSchedule | None = None):
        self.limits = limits or RiskLimits()
        self.cost_schedule = cost_schedule or NSECostSchedule()

    def evaluate_trade(
        self,
        symbol: str,
        side: str,
        entry: float,
        stop_loss: float,
        target: float,
        state: RiskState,
        order_key: str | None = None,
    ) -> dict[str, Any]:
        lim = self.limits
        if lim.kill_switch_active:
            return {"approved": False, "reason": "Emergency kill switch is ACTIVE."}
        if order_key and order_key in state.seen_order_keys:
            return {"approved": False, "reason": f"Duplicate order key blocked: {order_key}"}
        if side not in ("BUY", "SELL"):
            return {"approved": False, "reason": f"Unsupported side: {side}"}
        if side == "SELL" and not lim.allow_short_selling:
            return {"approved": False, "reason": "Short selling is disabled."}
        if state.daily_pnl <= -lim.max_daily_loss:
            return {"approved": False, "reason": f"Daily loss limit reached ({state.daily_pnl:.2f} <= -{lim.max_daily_loss:.2f})."}
        if state.trades_today >= lim.max_trades_per_day:
            return {"approved": False, "reason": f"Max trades/day reached ({state.trades_today}/{lim.max_trades_per_day})."}
        if state.open_positions >= lim.max_concurrent_positions:
            return {"approved": False, "reason": f"Max concurrent positions reached ({state.open_positions}/{lim.max_concurrent_positions})."}
        if state.consecutive_losses >= lim.max_consecutive_losses:
            return {"approved": False, "reason": f"Consecutive-loss lockout ({state.consecutive_losses} >= {lim.max_consecutive_losses})."}

        dd_pct = 0.0
        if state.peak_equity > 0:
            dd_pct = (state.peak_equity - state.current_equity) / state.peak_equity * 100.0
        if dd_pct >= lim.max_drawdown_pct:
            return {"approved": False, "reason": f"Max portfolio drawdown reached ({dd_pct:.2f}% >= {lim.max_drawdown_pct:.2f}%)."}

        if min(entry, stop_loss, target) <= 0:
            return {"approved": False, "reason": "Entry, stop-loss, and target must be positive."}
        if side == "BUY" and not (stop_loss < entry < target):
            return {"approved": False, "reason": "BUY requires stop_loss < entry < target."}
        if side == "SELL" and not (target < entry < stop_loss):
            return {"approved": False, "reason": "SELL requires target < entry < stop_loss."}

        per_share_risk = abs(entry - stop_loss)
        per_share_reward = abs(target - entry)
        rr = per_share_reward / per_share_risk
        if rr + 1e-9 < lim.min_reward_to_risk:
            return {"approved": False, "reason": f"Reward/risk {rr:.2f} below minimum {lim.min_reward_to_risk:.2f}."}

        allowed_risk = min(lim.max_risk_per_trade_abs, lim.starting_capital * (lim.max_risk_per_trade_pct / 100.0))
        qty_by_risk = int(allowed_risk // per_share_risk)
        qty_by_cap = int(state.current_equity // entry)
        qty = min(qty_by_risk, qty_by_cap)
        if qty < 1:
            return {"approved": False, "reason": "Position sizing permits zero shares under current risk/capital limits."}

        buy_p = entry if side == "BUY" else target
        sell_p = target if side == "BUY" else entry
        costs = estimate_intraday_costs(buy_p, sell_p, qty, self.cost_schedule)
        slippage = round(qty * entry * lim.slippage_pct_per_leg * 2.0, 2)
        planned_risk = round(qty * per_share_risk, 2)
        planned_reward = round(qty * per_share_reward, 2)

        if order_key:
            state.seen_order_keys.add(order_key)

        return {
            "approved": True,
            "symbol": symbol,
            "side": side,
            "quantity": qty,
            "planned_risk": planned_risk,
            "planned_reward": planned_reward,
            "reward_to_risk": round(rr, 2),
            "estimated_charges": costs["total_charges"],
            "estimated_slippage": slippage,
            "charge_breakdown": costs,
            "net_expected_target_profit": round(planned_reward - costs["total_charges"] - slippage, 2),
            "mode": "PAPER_ONLY",
        }
