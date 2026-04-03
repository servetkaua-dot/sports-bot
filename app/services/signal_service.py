from __future__ import annotations
from datetime import date, timedelta
from typing import Any
from app.clients.thesportsdb_client import TheSportsDBClient
from app.services.scoring import build_form_from_events, score_match
from app.services.sports_catalog import SPORTS
from app.services.odds_service import OddsService, synthetic_odds_from_model_prob
from app.services.value_service import implied_probability, value_edge_percent, vip_tier
from app.services.cache_service import append_training_row
from app.services.ml_service import load_model, predict_model_prob

client = TheSportsDBClient()
odds_service = OddsService()
model = load_model()
PER_SPORT_RETURN_LIMIT = 5
PER_SPORT_SCAN_LIMIT = 8

def _fmt_time(event: dict[str, Any]) -> str:
    return ((event.get("dateEvent") or "") + " " + (event.get("strTime") or "")).strip()

def _sport_title_from_key(key: str) -> str:
    return SPORTS[key]["button"].split(" ", 1)[1]

def _normalize_prediction(prediction: str, sport_key: str) -> str:
    p = (prediction or "").strip().upper()
    if not p:
        return "HOME_WIN"
    if p == "DRAW" and sport_key in {"basketball", "tennis", "volleyball", "baseball", "hockey"}:
        return "HOME_WIN"
    if p == "OVER":
        if sport_key in {"football", "hockey", "baseball"}:
            return "OVER_1.5"
        return "OVER"
    return p

def _fallback_signal(event: dict[str, Any], sport_key: str) -> dict[str, Any]:
    home_name = event.get("strHomeTeam") or "Home"
    away_name = event.get("strAwayTeam") or "Away"
    confidence = 61
    model_prob = 0.56
    odds = synthetic_odds_from_model_prob(model_prob)
    market_prob = implied_probability(odds) or 0.0
    edge = value_edge_percent(model_prob, odds)
    return {
        "sport_key": sport_key,
        "sport": _sport_title_from_key(sport_key),
        "league": event.get("strLeague") or "-",
        "match": f"{home_name} vs {away_name}",
        "time": _fmt_time(event),
        "date_event": event.get("dateEvent") or "",
        "final_home_score": event.get("intHomeScore"),
        "final_away_score": event.get("intAwayScore"),
        "prediction": "HOME_WIN",
        "alt_prediction": "OVER_1.5" if sport_key in {"football", "hockey", "baseball"} else "OVER",
        "confidence": confidence,
        "category": vip_tier(confidence, edge),
        "reason": "Fallback signal based on home edge while data is limited.",
        "score_total": 0.0,
        "expected_total": 0.0,
        "model_prob": round(model_prob * 100, 1),
        "odds": odds,
        "market_prob": round(market_prob * 100, 1),
        "edge_percent": edge,
    }

async def _fetch_events_for_sport(sport_key: str) -> list[dict[str, Any]]:
    sport_name = SPORTS[sport_key]["name"]
    days = [date.today().isoformat(), (date.today() + timedelta(days=1)).isoformat()]
    events = await client.events_by_dates(sport_name, days)
    out = []; seen = set()
    for e in events:
        home = e.get("strHomeTeam"); away = e.get("strAwayTeam")
        if not home or not away:
            continue
        key = str(e.get("idEvent") or f"{home}|{away}|{e.get('dateEvent')}|{e.get('strTime')}")
        if key in seen:
            continue
        seen.add(key); out.append(e)
    return out

async def _build_signal_for_event(sport_key: str, event: dict[str, Any], odds_rows: list[dict]) -> dict[str, Any] | None:
    home_name = event.get("strHomeTeam"); away_name = event.get("strAwayTeam")
    home_id = event.get("idHomeTeam"); away_id = event.get("idAwayTeam")
    if not home_name or not away_name:
        return None
    if not home_id or not away_id:
        return _fallback_signal(event, sport_key)
    try:
        home_last = await client.team_last_events(str(home_id))
        away_last = await client.team_last_events(str(away_id))
    except Exception:
        return _fallback_signal(event, sport_key)
    home_form = build_form_from_events(home_last, home_name)
    away_form = build_form_from_events(away_last, away_name)
    if home_form.games < 2 or away_form.games < 2:
        return _fallback_signal(event, sport_key)
    scored = score_match(home_form, away_form, sport_key)
    prediction = _normalize_prediction(scored.get("prediction", "HOME_WIN"), sport_key)
    alt_prediction = _normalize_prediction(scored.get("alt_prediction", "OVER_1.5"), sport_key)
    features = [
        home_form.win_rate, away_form.win_rate, home_form.scored_avg, away_form.scored_avg,
        home_form.conceded_avg, away_form.conceded_avg, home_form.recent_points, away_form.recent_points,
        float(scored.get("score_total", 0.0)),
    ]
    ml_prob = predict_model_prob(model, features)
    rule_prob = float(scored.get("model_prob", 0.56))
    model_prob = ml_prob if ml_prob is not None else rule_prob
    odds = odds_service.match_event_odds(f"{home_name} vs {away_name}", _fmt_time(event), odds_rows)
    if odds is None:
        odds = synthetic_odds_from_model_prob(model_prob)
    market_prob = implied_probability(odds) or 0.0
    edge = value_edge_percent(model_prob, odds)
    confidence = int(scored.get("confidence", 60))
    confidence = max(confidence, int(max(58, min(92, round(model_prob * 100)))))
    tier = vip_tier(confidence, edge)
    row = {
        "sport_key": sport_key,
        "sport": _sport_title_from_key(sport_key),
        "league": event.get("strLeague") or "-",
        "match": f"{home_name} vs {away_name}",
        "time": _fmt_time(event),
        "date_event": event.get("dateEvent") or "",
        "final_home_score": event.get("intHomeScore"),
        "final_away_score": event.get("intAwayScore"),
        "prediction": prediction,
        "alt_prediction": alt_prediction,
        "confidence": confidence,
        "category": tier,
        "reason": scored.get("reason", "Model-based signal."),
        "score_total": float(scored.get("score_total", 0.0)),
        "expected_total": float(scored.get("expected_total", 0.0)),
        "model_prob": round(model_prob * 100, 1),
        "odds": round(float(odds), 2),
        "market_prob": round(market_prob * 100, 1),
        "edge_percent": edge,
    }
    append_training_row({
        "sport": sport_key,
        "match": row["match"],
        "league": row["league"],
        "time": row["time"],
        "features": features,
        "prediction": row["prediction"],
        "model_prob": row["model_prob"],
        "odds": row["odds"],
        "market_prob": row["market_prob"],
        "edge_percent": row["edge_percent"],
        "result": None,
    })
    return row

async def get_signals_for_sport(sport_key: str) -> list[dict[str, Any]]:
    events = await _fetch_events_for_sport(sport_key)
    if not events:
        return []
    odds_rows = await odds_service.fetch_sport_odds(sport_key)
    rows = []
    for e in events[:PER_SPORT_SCAN_LIMIT]:
        try:
            sig = await _build_signal_for_event(sport_key, e, odds_rows)
            if sig:
                rows.append(sig)
        except Exception as exc:
            print(f"skip event error [{sport_key}]:", exc)
    rows.sort(key=lambda x: (x.get("edge_percent", 0.0), int(x.get("confidence", 0)), float(x.get("score_total", 0.0))), reverse=True)
    return rows[:PER_SPORT_RETURN_LIMIT]

async def get_top_signals() -> list[dict[str, Any]]:
    rows = []
    for sport_key in SPORTS:
        try:
            rows.extend((await get_signals_for_sport(sport_key))[:3])
        except Exception as exc:
            print("top signals sport error:", sport_key, exc)
    rows.sort(key=lambda x: (x.get("edge_percent", 0.0), int(x.get("confidence", 0)), float(x.get("score_total", 0.0))), reverse=True)
    return rows[:5]
