"""Deterministic market-intelligence features; research and paper use only."""
from __future__ import annotations
import pandas as pd
import numpy as np

def _validate(df):
    required={"open","high","low","close","volume"}
    missing=required-set(df.columns)
    if missing: raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")
    if len(df)<30: raise ValueError("At least 30 completed candles are required")
    x=df.copy()
    for c in required: x[c]=pd.to_numeric(x[c], errors="coerce")
    if x[list(required)].isna().any().any(): raise ValueError("OHLCV contains missing/non-numeric values")
    if (x[["open","high","low","close"]]<=0).any().any(): raise ValueError("Prices must be positive")
    if (x.high < x[["open","close","low"]].max(axis=1)).any() or (x.low > x[["open","close","high"]].min(axis=1)).any():
        raise ValueError("Invalid OHLC candle geometry")
    return x

def add_features(df):
    x=_validate(df)
    prev=x.close.shift()
    tr=pd.concat([(x.high-x.low),(x.high-prev).abs(),(x.low-prev).abs()],axis=1).max(axis=1)
    x["atr14"]=tr.rolling(14,min_periods=14).mean()
    x["ema9"]=x.close.ewm(span=9,adjust=False).mean()
    x["ema20"]=x.close.ewm(span=20,adjust=False).mean()
    x["ema50"]=x.close.ewm(span=50,adjust=False).mean()
    delta=x.close.diff()
    gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rs=gain/loss.replace(0,np.nan)
    x["rsi14"]=100-(100/(1+rs))
    x["volume_sma20"]=x.volume.rolling(20,min_periods=10).mean()
    x["relative_volume"]=x.volume/x.volume_sma20.replace(0,np.nan)
    x["vwap_session"]=(x.close*x.volume).groupby(x.index.date).cumsum()/x.volume.groupby(x.index.date).cumsum().replace(0,np.nan) if hasattr(x.index,"date") else (x.close*x.volume).cumsum()/x.volume.cumsum().replace(0,np.nan)
    x["prior_20_high"]=x.high.shift(1).rolling(20).max()
    x["prior_20_low"]=x.low.shift(1).rolling(20).min()
    return x

def market_regime(df):
    x=add_features(df); r=x.iloc[-1]
    if pd.isna(r.ema50) or pd.isna(r.atr14): return {"regime":"insufficient_history"}
    slope=(x.ema20.iloc[-1]-x.ema20.iloc[-6]) if len(x)>=6 else 0
    if r.atr14/r.close > .025: regime="high_volatility"
    elif r.close>r.ema20>r.ema50 and slope>0: regime="uptrend"
    elif r.close<r.ema20<r.ema50 and slope<0: regime="downtrend"
    else: regime="range_or_transition"
    return {"regime":regime,"atr_pct":float(r.atr14/r.close*100),"ema20_slope":float(slope)}

def candle_features(row):
    rng=max(float(row.high-row.low),1e-12)
    body=abs(float(row.close-row.open))
    upper=float(row.high-max(row.open,row.close))
    lower=float(min(row.open,row.close)-row.low)
    return {"body_ratio":body/rng,"upper_wick_ratio":upper/rng,"lower_wick_ratio":lower/rng,
            "bullish":bool(row.close>row.open),"bearish":bool(row.close<row.open)}

def detect_candlesticks(df):
    x=_validate(df); out=[]
    a=x.iloc[-1]; f=candle_features(a)
    if f["body_ratio"]<=.10: out.append("doji")
    if f["lower_wick_ratio"]>=.55 and f["body_ratio"]<=.35 and f["upper_wick_ratio"]<=.20: out.append("hammer_or_hanging_man_context_required")
    if f["upper_wick_ratio"]>=.55 and f["body_ratio"]<=.35 and f["lower_wick_ratio"]<=.20: out.append("shooting_star_or_inverted_hammer_context_required")
    if len(x)>=2:
        p=x.iloc[-2]
        if p.close<p.open and a.close>a.open and a.open<=p.close and a.close>=p.open: out.append("bullish_engulfing")
        if p.close>p.open and a.close<a.open and a.open>=p.close and a.close<=p.open: out.append("bearish_engulfing")
        if p.close<p.open and a.close>a.open and a.open>p.close and a.close<p.open: out.append("bullish_harami")
        if p.close>p.open and a.close<a.open and a.open<p.close and a.close>p.open: out.append("bearish_harami")
    return out

def analyze_market(df):
    x=add_features(df); r=x.iloc[-1]
    regime=market_regime(x)
    patterns=detect_candlesticks(x)
    checks={
      "trend_up":bool(r.close>r.ema20>r.ema50) if pd.notna(r.ema50) else False,
      "trend_down":bool(r.close<r.ema20<r.ema50) if pd.notna(r.ema50) else False,
      "rsi":None if pd.isna(r.rsi14) else round(float(r.rsi14),2),
      "relative_volume":None if pd.isna(r.relative_volume) else round(float(r.relative_volume),2),
      "above_vwap":bool(r.close>r.vwap_session) if pd.notna(r.vwap_session) else False,
      "breakout_up":bool(r.close>r.prior_20_high) if pd.notna(r.prior_20_high) else False,
      "breakdown":bool(r.close<r.prior_20_low) if pd.notna(r.prior_20_low) else False,
    }
    return {"regime":regime,"patterns":patterns,"checks":checks,
            "warning":"Completed-bar deterministic analysis only; not a prediction or trade instruction."}
