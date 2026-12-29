"""NSE equity trading session rules, tick rounding, holiday config, and cost model."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, time, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
NSE_PRE_OPEN_START = time(9, 0)
NSE_OPEN = time(9, 15)
NSE_CLOSE = time(15, 30)
NSE_INTRADAY_SQUAREOFF_DEFAULT = time(15, 15)

# Configurable baseline list; update annually from official NSE holiday circulars.
DEFAULT_NSE_HOLIDAYS_2026 = frozenset(
    {
        "2026-01-26",
        "2026-03-03",
        "2026-03-26",
        "2026-03-31",
        "2026-04-03",
        "2026-04-14",
        "2026-05-01",
        "2026-05-28",
        "2026-06-26",
        "2026-09-14",
        "2026-10-02",
        "2026-10-20",
        "2026-11-10",
        "2026-11-24",
        "2026-12-25",
    }
)


@dataclass(frozen=True)
class NSECostSchedule:
    """Configurable NSE cash-equity intraday statutory & brokerage fee assumptions."""
    brokerage_pct: float = 0.0003          # 0.03% per leg
    brokerage_cap_per_order: float = 20.0  # Rs. 20 cap per executed order
    stt_sell_pct: float = 0.00025          # 0.025% on sell turnover (intraday equity)
    exchange_txn_pct: float = 0.0000297    # NSE equity cash transaction fee
    sebi_turnover_pct: float = 0.000001    # Rs. 10 per crore
    stamp_duty_buy_pct: float = 0.00003    # 0.003% on buy turnover (intraday)
    gst_pct: float = 0.18                  # 18% on brokerage + exchange + SEBI fees


def round_to_tick(price: float, tick_size: float = 0.05) -> float:
    if tick_size <= 0:
        raise ValueError("tick_size must be positive")
    return round(round(price / tick_size) * tick_size, 2)


def is_trading_day(d: date | str, holidays: frozenset[str] = DEFAULT_NSE_HOLIDAYS_2026) -> bool:
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    return d.weekday() < 5 and d.isoformat() not in holidays


def is_market_open(dt: datetime, holidays: frozenset[str] = DEFAULT_NSE_HOLIDAYS_2026) -> bool:
    local = dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
    return is_trading_day(local.date(), holidays) and (NSE_OPEN <= local.time() <= NSE_CLOSE)


def estimate_intraday_costs(
    buy_price: float,
    sell_price: float,
    quantity: int,
    schedule: NSECostSchedule | None = None,
) -> dict[str, float]:
    """Estimate round-trip NSE cash-equity intraday brokerage, taxes, and fees."""
    if quantity <= 0 or buy_price <= 0 or sell_price <= 0:
        raise ValueError("buy_price, sell_price, and quantity must be positive")
    s = schedule or NSECostSchedule()
    buy_turnover = buy_price * quantity
    sell_turnover = sell_price * quantity
    total_turnover = buy_turnover + sell_turnover

    brok_buy = min(buy_turnover * s.brokerage_pct, s.brokerage_cap_per_order)
    brok_sell = min(sell_turnover * s.brokerage_pct, s.brokerage_cap_per_order)
    brokerage = brok_buy + brok_sell
    stt = sell_turnover * s.stt_sell_pct
    exchange = total_turnover * s.exchange_txn_pct
    sebi = total_turnover * s.sebi_turnover_pct
    stamp = buy_turnover * s.stamp_duty_buy_pct
    gst = (brokerage + exchange + sebi) * s.gst_pct
    total = brokerage + stt + exchange + sebi + stamp + gst
    return {
        "buy_turnover": round(buy_turnover, 2),
        "sell_turnover": round(sell_turnover, 2),
        "brokerage": round(brokerage, 2),
        "stt": round(stt, 2),
        "exchange_txn": round(exchange, 2),
        "sebi_charges": round(sebi, 4),
        "stamp_duty": round(stamp, 2),
        "gst": round(gst, 2),
        "total_charges": round(total, 2),
    }


def opening_gap_info(prev_close: float, curr_open: float) -> dict[str, float | str]:
    if prev_close <= 0 or curr_open <= 0:
        raise ValueError("Prices must be positive")
    gap_pct = (curr_open - prev_close) / prev_close * 100.0
    if gap_pct >= 0.5:
        label = "gap_up"
    elif gap_pct <= -0.5:
        label = "gap_down"
    else:
        label = "flat_open"
    return {"gap_points": round(curr_open - prev_close, 4), "gap_pct": round(gap_pct, 3), "type": label}
