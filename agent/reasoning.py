from __future__ import annotations
from typing import Any

def explain_candidate(candidate: dict[str, Any], market_context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministic, auditable explanation layer; it does not use an LLM."""
    context = market_context or {}
    checks = []
    score = 0
    def check(name, passed, detail, weight=1):
        nonlocal score
        checks.append({"check": name, "passed": bool(passed), "detail": detail, "weight": weight})
        if passed: score += weight
    rr = float(candidate.get("reward_risk", 0) or 0)
    trend = context.get("trend", "unknown")
    volume_ok = context.get("volume_confirmation", False)
    check("risk_reward", rr >= 2.0, f"Reward/risk={rr:.2f}; baseline requires at least 2.0", 2)
    check("trend_alignment", trend in {"uptrend", "bullish"}, f"Market trend={trend}", 1)
    check("volume_confirmation", volume_ok, f"Volume confirmation={volume_ok}", 1)
    approved = all(c["passed"] for c in checks)
    return {
        "decision": "REVIEW_FOR_PAPER_ONLY" if approved else "REJECT_OR_WAIT",
        "score": score, "maximum_score": sum(c["weight"] for c in checks),
        "checks": checks,
        "limitations": ["Rule-based explanation, not machine learning.",
                        "No guarantee of profitability.",
                        "Requires validated historical and out-of-sample testing.",
                        "Never sends broker orders."]
    }
