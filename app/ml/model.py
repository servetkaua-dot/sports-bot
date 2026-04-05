from __future__ import annotations

import math
from typing import Any


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def market_probability(decimal_odds: float | None) -> float:
    if not decimal_odds or decimal_odds <= 1.01:
        return 0.50
    return clamp(1.0 / decimal_odds, 0.01, 0.99)


def confidence_label(edge_percent: float) -> str:
    if edge_percent >= 8:
        return "💎 VIP Elite"
    if edge_percent >= 5:
        return "🔥 VIP Strong"
    return "👀 Watchlist"


def category_from_confidence(confidence: int) -> str:
    if confidence >= 78:
        return "🟢 Safe"
    if confidence >= 66:
        return "🟡 Medium"
    return "🔴 Risky"


def build_feature_score(match: dict[str, Any]) -> float:
    home_form_points = float(match.get("home_form_points", 0.0))
    away_form_points = float(match.get("away_form_points", 0.0))

    home_win_rate = float(match.get("home_win_rate", 0.0))
    away_win_rate = float(match.get("away_win_rate", 0.0))

    home_attack = float(match.get("home_attack_avg", 0.0))
    away_attack = float(match.get("away_attack_avg", 0.0))

    home_defense = float(match.get("home_defense_avg", 0.0))
    away_defense = float(match.get("away_defense_avg", 0.0))

    home_consistency = float(match.get("home_consistency", 0.0))
    away_consistency = float(match.get("away_consistency", 0.0))

    home_advantage = float(match.get("home_advantage", 0.0))

    form_edge = (home_form_points - away_form_points) * 0.22
    win_rate_edge = (home_win_rate - away_win_rate) * 1.60
    attack_edge = (home_attack - away_attack) * 0.45
    defense_edge = (away_defense - home_defense) * 0.28
    consistency_edge = (home_consistency - away_consistency) * 0.70
    home_edge = home_advantage * 0.55

    return (
        form_edge
        + win_rate_edge
        + attack_edge
        + defense_edge
        + consistency_edge
        + home_edge
    )


def model_probability_from_features(match: dict[str, Any]) -> float:
    score = build_feature_score(match)
    market_prob = market_probability(match.get("home_odds"))
    raw_model = sigmoid(score)
    blended = (market_prob * 0.48) + (raw_model * 0.52)
    return clamp(blended, 0.03, 0.97)


def build_signal(match: dict[str, Any]) -> dict[str, Any] | None:
    home_odds = float(match.get("home_odds", 1.90) or 1.90)
    away_odds = float(match.get("away_odds", 1.90) or 1.90)

    if home_odds < 1.20 or home_odds > 5.50:
        return None

    model_prob = model_probability_from_features(match)
    market_prob = market_probability(home_odds)
    edge = (model_prob - market_prob) * 100.0

    if edge < 1.5:
        return None

    confidence = int(clamp(56 + edge * 2.7, 56, 92))
    tier = confidence_label(edge)
    category = category_from_confidence(confidence)

    expected_total = (
        float(match.get("home_attack_avg", 0.0))
        + float(match.get("away_attack_avg", 0.0))
    )

    prediction = "HOME_WIN" if edge >= 0 else "AWAY_WIN"
    alt_prediction = "OVER_1.5" if expected_total >= 2.2 else "UNDER_3.5"

    return {
        "prediction": prediction,
        "alt_prediction": alt_prediction,
        "odds": round(home_odds, 2),
        "away_odds": round(away_odds, 2),
        "model_probability": round(model_prob * 100.0, 1),
        "market_probability": round(market_prob * 100.0, 1),
        "edge_percent": round(edge, 2),
        "confidence": confidence,
        "tier": tier,
        "category": category,
        "expected_total": round(expected_total, 2),
        "reason": (
            "Real form, win rate, attack/defense balance, consistency and home edge "
            "are stronger than market expectation."
        ),
    }
