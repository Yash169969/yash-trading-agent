"""Comprehensive, strictly causal technical-indicator library for NSE intraday analysis.

All functions operate on completed OHLCV DataFrames (columns: open, high, low, close, volume)
and preserve input ordering without introducing look-ahead bias.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_OHLCV = {"open", "high", "low", "close", "volume"}


def validate_ohlcv_df(df: pd.DataFrame, min_bars: int = 1) -> pd.DataFrame:
    """Validate and coerce an OHLCV DataFrame to numeric values."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame")
    missing = REQUIRED_OHLCV - set(df.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")
    if len(df) < min_bars:
        raise ValueError(f"Expected at least {min_bars} bars, got {len(df)}")
    out = df.copy()
    for col in REQUIRED_OHLCV:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    if out[["open", "high", "low", "close", "volume"]].isna().any().any():
        raise ValueError("OHLCV contains NaN or non-numeric values")
    if (out[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("OHLC prices must be strictly positive")
    if (out["volume"] < 0).any():
        raise ValueError("Volume cannot be negative")
    if (out["high"] < out[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid candle: high < max(open, close, low)")
    if (out["low"] > out[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Invalid candle: low > min(open, close, high)")
    return out


def sma(series: pd.Series, period: int) -> pd.Series:
    if period <= 0:
        raise ValueError("period must be positive")
    return series.rolling(period, min_periods=period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    if period <= 0:
        raise ValueError("period must be positive")
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def wma(series: pd.Series, period: int) -> pd.Series:
    if period <= 0:
        raise ValueError("period must be positive")
    weights = np.arange(1, period + 1, dtype=float)
    return series.rolling(period, min_periods=period).apply(
        lambda x: float(np.dot(x, weights) / weights.sum()), raw=True
    )


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - prev_close).abs()
    tr3 = (df["low"] - prev_close).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    tr = true_range(df)
    return tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    out = out.where(avg_loss != 0.0, np.where(avg_gain > 0.0, 100.0, 50.0))
    return out.where(avg_gain.notna(), np.nan)


def macd(
    series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> pd.DataFrame:
    macd_line = ema(series, fast) - ema(series, slow)
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame(
        {"macd": macd_line, "macd_signal": signal_line, "macd_hist": histogram},
        index=series.index,
    )


def bollinger_bands(
    series: pd.Series, period: int = 20, std_mult: float = 2.0
) -> pd.DataFrame:
    mid = sma(series, period)
    std = series.rolling(period, min_periods=period).std(ddof=0)
    upper = mid + std_mult * std
    lower = mid - std_mult * std
    width = (upper - lower) / mid.replace(0.0, np.nan)
    pct_b = (series - lower) / (upper - lower).replace(0.0, np.nan)
    return pd.DataFrame(
        {
            "bb_mid": mid,
            "bb_upper": upper,
            "bb_lower": lower,
            "bb_width": width,
            "bb_pct_b": pct_b,
        },
        index=series.index,
    )


def keltner_channels(
    df: pd.DataFrame, ema_period: int = 20, atr_period: int = 14, mult: float = 1.5
) -> pd.DataFrame:
    mid = ema(df["close"], ema_period)
    a = atr(df, atr_period)
    return pd.DataFrame(
        {"kc_mid": mid, "kc_upper": mid + mult * a, "kc_lower": mid - mult * a},
        index=df.index,
    )


def donchian_channels(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
    upper = df["high"].shift(1).rolling(period, min_periods=period).max()
    lower = df["low"].shift(1).rolling(period, min_periods=period).min()
    mid = (upper + lower) / 2.0
    return pd.DataFrame(
        {"dc_upper": upper, "dc_lower": lower, "dc_mid": mid}, index=df.index
    )


def dmi_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    up_move = df["high"].diff()
    down_move = -df["low"].diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    plus_dm_s = pd.Series(plus_dm, index=df.index)
    minus_dm_s = pd.Series(minus_dm, index=df.index)
    tr_s = true_range(df)
    tr_sm = tr_s.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    plus_di = 100.0 * plus_dm_s.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / tr_sm.replace(0.0, np.nan)
    minus_di = 100.0 * minus_dm_s.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / tr_sm.replace(0.0, np.nan)
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)
    adx = dx.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    return pd.DataFrame(
        {"plus_di": plus_di, "minus_di": minus_di, "adx": adx}, index=df.index
    )


def supertrend(
    df: pd.DataFrame, period: int = 10, multiplier: float = 3.0
) -> pd.DataFrame:
    hl2 = (df["high"] + df["low"]) / 2.0
    a = atr(df, period)
    basic_upper = hl2 + multiplier * a
    basic_lower = hl2 - multiplier * a

    final_upper = basic_upper.copy()
    final_lower = basic_lower.copy()
    direction = pd.Series(index=df.index, dtype=float)
    st = pd.Series(index=df.index, dtype=float)

    for i in range(len(df)):
        if pd.isna(a.iloc[i]):
            continue
        if i == 0 or pd.isna(final_upper.iloc[i - 1]):
            final_upper.iloc[i] = basic_upper.iloc[i]
            final_lower.iloc[i] = basic_lower.iloc[i]
            direction.iloc[i] = 1.0
            st.iloc[i] = final_lower.iloc[i]
            continue
        if basic_upper.iloc[i] < final_upper.iloc[i - 1] or df["close"].iloc[i - 1] > final_upper.iloc[i - 1]:
            final_upper.iloc[i] = basic_upper.iloc[i]
        else:
            final_upper.iloc[i] = final_upper.iloc[i - 1]

        if basic_lower.iloc[i] > final_lower.iloc[i - 1] or df["close"].iloc[i - 1] < final_lower.iloc[i - 1]:
            final_lower.iloc[i] = basic_lower.iloc[i]
        else:
            final_lower.iloc[i] = final_lower.iloc[i - 1]

        prev_st = st.iloc[i - 1]
        if prev_st == final_upper.iloc[i - 1]:
            direction.iloc[i] = 1.0 if df["close"].iloc[i] > final_upper.iloc[i] else -1.0
        else:
            direction.iloc[i] = -1.0 if df["close"].iloc[i] < final_lower.iloc[i] else 1.0
        st.iloc[i] = final_lower.iloc[i] if direction.iloc[i] == 1.0 else final_upper.iloc[i]

    return pd.DataFrame(
        {"supertrend": st, "supertrend_dir": direction}, index=df.index
    )


def stochastic(
    df: pd.DataFrame, k_period: int = 14, d_period: int = 3
) -> pd.DataFrame:
    low_min = df["low"].rolling(k_period, min_periods=k_period).min()
    high_max = df["high"].rolling(k_period, min_periods=k_period).max()
    k = 100.0 * (df["close"] - low_min) / (high_max - low_min).replace(0.0, np.nan)
    d = k.rolling(d_period, min_periods=d_period).mean()
    return pd.DataFrame({"stoch_k": k, "stoch_d": d}, index=df.index)


def stochastic_rsi(
    series: pd.Series, rsi_period: int = 14, stoch_period: int = 14, smooth: int = 3
) -> pd.DataFrame:
    r = rsi(series, rsi_period)
    r_min = r.rolling(stoch_period, min_periods=stoch_period).min()
    r_max = r.rolling(stoch_period, min_periods=stoch_period).max()
    raw = 100.0 * (r - r_min) / (r_max - r_min).replace(0.0, np.nan)
    k = raw.rolling(smooth, min_periods=smooth).mean()
    d = k.rolling(smooth, min_periods=smooth).mean()
    return pd.DataFrame({"stoch_rsi_k": k, "stoch_rsi_d": d}, index=series.index)


def cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    sma_tp = tp.rolling(period, min_periods=period).mean()
    mad = tp.rolling(period, min_periods=period).apply(
        lambda x: float(np.mean(np.abs(x - np.mean(x)))), raw=True
    )
    return (tp - sma_tp) / (0.015 * mad.replace(0.0, np.nan))


def roc(series: pd.Series, period: int = 10) -> pd.Series:
    return 100.0 * (series / series.shift(period).replace(0.0, np.nan) - 1.0)


def momentum(series: pd.Series, period: int = 10) -> pd.Series:
    return series - series.shift(period)


def vwap(df: pd.DataFrame, session_grouped: bool = True) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    pv = tp * df["volume"]
    if session_grouped and isinstance(df.index, pd.DatetimeIndex):
        dates = df.index.date
        return pv.groupby(dates).cumsum() / df["volume"].groupby(dates).cumsum().replace(0.0, np.nan)
    return pv.cumsum() / df["volume"].cumsum().replace(0.0, np.nan)


def anchored_vwap(df: pd.DataFrame, anchor_index: int) -> pd.Series:
    if anchor_index < 0 or anchor_index >= len(df):
        raise ValueError("anchor_index out of range")
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    out = pd.Series(np.nan, index=df.index, dtype=float)
    pv = (tp.iloc[anchor_index:] * df["volume"].iloc[anchor_index:]).cumsum()
    vv = df["volume"].iloc[anchor_index:].cumsum().replace(0.0, np.nan)
    out.iloc[anchor_index:] = pv / vv
    return out


def obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff().fillna(0.0))
    return (direction * df["volume"]).cumsum()


def mfi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    rmf = tp * df["volume"]
    diff = tp.diff()
    pos_mf = rmf.where(diff > 0, 0.0)
    neg_mf = rmf.where(diff < 0, 0.0)
    pos_sum = pos_mf.rolling(period, min_periods=period).sum()
    neg_sum = neg_mf.rolling(period, min_periods=period).sum()
    mr = pos_sum / neg_sum.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + mr))
    return out.where(neg_sum != 0.0, np.where(pos_sum > 0.0, 100.0, 50.0)).where(pos_sum.notna(), np.nan)


def cmf(df: pd.DataFrame, period: int = 20) -> pd.Series:
    rng = (df["high"] - df["low"]).replace(0.0, np.nan)
    mfm = ((df["close"] - df["low"]) - (df["high"] - df["close"])) / rng
    mfv = mfm.fillna(0.0) * df["volume"]
    return mfv.rolling(period, min_periods=period).sum() / df["volume"].rolling(period, min_periods=period).sum().replace(0.0, np.nan)


def relative_volume(df: pd.DataFrame, period: int = 20) -> pd.Series:
    vol_ma = df["volume"].shift(1).rolling(period, min_periods=max(5, period // 2)).mean()
    return df["volume"] / vol_ma.replace(0.0, np.nan)


def historical_volatility(series: pd.Series, period: int = 20, annualize: float = 252.0) -> pd.Series:
    log_ret = np.log(series / series.shift(1))
    return log_ret.rolling(period, min_periods=period).std() * np.sqrt(annualize)


def realized_volatility(series: pd.Series, period: int = 20) -> pd.Series:
    log_ret = np.log(series / series.shift(1))
    return np.sqrt((log_ret ** 2).rolling(period, min_periods=period).sum())


def classic_pivots(high: float, low: float, close: float) -> dict[str, float]:
    p = (high + low + close) / 3.0
    return {
        "pivot": round(p, 4),
        "r1": round(2 * p - low, 4),
        "s1": round(2 * p - high, 4),
        "r2": round(p + (high - low), 4),
        "s2": round(p - (high - low), 4),
        "r3": round(high + 2 * (p - low), 4),
        "s3": round(low - 2 * (high - p), 4),
    }


def fibonacci_levels(swing_high: float, swing_low: float) -> dict[str, dict[str, float]]:
    diff = swing_high - swing_low
    return {
        "retracements_from_high": {
            "0.236": round(swing_high - 0.236 * diff, 4),
            "0.382": round(swing_high - 0.382 * diff, 4),
            "0.500": round(swing_high - 0.500 * diff, 4),
            "0.618": round(swing_high - 0.618 * diff, 4),
            "0.786": round(swing_high - 0.786 * diff, 4),
        },
        "extensions_up": {
            "1.272": round(swing_low + 1.272 * diff, 4),
            "1.618": round(swing_low + 1.618 * diff, 4),
            "2.000": round(swing_low + 2.000 * diff, 4),
        },
    }


def opening_range(df: pd.DataFrame, bars: int = 3) -> dict[str, float | None]:
    """Compute opening-range high/low/width from the first N bars of the latest session."""
    if len(df) < bars:
        return {"or_high": None, "or_low": None, "or_width": None, "or_bars": bars}
    if isinstance(df.index, pd.DatetimeIndex):
        last_date = df.index[-1].date()
        session = df[df.index.date == last_date]
    else:
        session = df
    if len(session) < bars:
        return {"or_high": None, "or_low": None, "or_width": None, "or_bars": bars}
    orb = session.iloc[:bars]
    h = float(orb["high"].max())
    l = float(orb["low"].min())
    return {"or_high": round(h, 4), "or_low": round(l, 4), "or_width": round(h - l, 4), "or_bars": bars}


def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Attach the full technical indicator suite to a validated copy of df."""
    x = validate_ohlcv_df(df, min_bars=1)
    x["sma20"] = sma(x["close"], 20)
    x["sma50"] = sma(x["close"], 50)
    x["ema9"] = ema(x["close"], 9)
    x["ema20"] = ema(x["close"], 20)
    x["ema21"] = ema(x["close"], 21)
    x["ema50"] = ema(x["close"], 50)
    x["wma20"] = wma(x["close"], 20)
    x["atr14"] = atr(x, 14)
    x["rsi14"] = rsi(x["close"], 14)
    x["vwap"] = vwap(x, session_grouped=True)
    x["vol_sma20"] = x["volume"].rolling(20, min_periods=10).mean()
    x["rvol"] = relative_volume(x, 20)
    x["obv"] = obv(x)
    x["mfi14"] = mfi(x, 14)
    x["cmf20"] = cmf(x, 20)
    x["cci20"] = cci(x, 20)
    x["roc10"] = roc(x["close"], 10)
    x["mom10"] = momentum(x["close"], 10)
    x["hv20"] = historical_volatility(x["close"], 20)
    x["rv20"] = realized_volatility(x["close"], 20)

    for frame in (
        macd(x["close"]),
        bollinger_bands(x["close"]),
        keltner_channels(x),
        donchian_channels(x),
        dmi_adx(x),
        supertrend(x),
        stochastic(x),
        stochastic_rsi(x["close"]),
    ):
        for col in frame.columns:
            x[col] = frame[col]

    return x
