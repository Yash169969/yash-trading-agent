"""Conservative explainable scoring gate. Never routes broker orders."""
from __future__ import annotations
from .intelligence import analyze_market

def score_setup(df, side="BUY", config=None):
    cfg=config or {}
    if cfg.get("paper_only",True) is not True:
        raise RuntimeError("Safety stop: this project is paper-only.")
    if side not in {"BUY","SELL"}: raise ValueError("side must be BUY or SELL")
    if side=="SELL" and not cfg.get("allow_short_selling",False):
        return {"decision":"REJECT","score":0,"reasons":["Short selling disabled"]}
    m=analyze_market(df); c=m["checks"]; reasons=[]; score=0
    if side=="BUY":
        tests=[("trend alignment",c["trend_up"],2),("above session VWAP",c["above_vwap"],1),
               ("relative volume >= 1.2",c["relative_volume"] is not None and c["relative_volume"]>=1.2,1),
               ("RSI between 50 and 75",c["rsi"] is not None and 50<=c["rsi"]<=75,1),
               ("not high volatility",m["regime"]["regime"]!="high_volatility",1)]
    else:
        tests=[("trend alignment",c["trend_down"],2),("below session VWAP",not c["above_vwap"],1),
               ("relative volume >= 1.2",c["relative_volume"] is not None and c["relative_volume"]>=1.2,1),
               ("RSI between 25 and 50",c["rsi"] is not None and 25<=c["rsi"]<=50,1),
               ("not high volatility",m["regime"]["regime"]!="high_volatility",1)]
    for name,ok,w in tests:
        reasons.append({"test":name,"passed":bool(ok),"weight":w})
        if ok: score+=w
    threshold=int(cfg.get("minimum_setup_score",5))
    return {"decision":"REVIEW_FOR_PAPER_ONLY" if score>=threshold else "WAIT_OR_REJECT",
            "side":side,"score":score,"threshold":threshold,"tests":reasons,
            "market_analysis":m,"no_order_sent":True}
