from __future__ import annotations

def implied_probability(odds: float | None) -> float | None:
    if odds is None:
        return None
    try:
        odds = float(odds)
        if odds <= 1:
            return None
        return 1 / odds
    except Exception:
        return None

def value_edge_percent(model_prob: float, odds: float | None) -> float:
    market_prob = implied_probability(odds)
    if market_prob is None:
        return 0.0
    return round((model_prob - market_prob) * 100, 2)

def vip_tier(confidence: int, edge_percent: float) -> str:
    if confidence >= 78 and edge_percent >= 8:
        return "💎 VIP Elite"
    if confidence >= 72 and edge_percent >= 6:
        return "🔥 VIP Strong"
    if confidence >= 65 and edge_percent >= 3:
        return "👀 Watchlist"
    return "🟡 Standard"
