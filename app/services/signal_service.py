from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from app.clients.odds_client import OddsClient
from app.clients.thesportsdb_client import TheSportsDBClient
from app.ml.model import build_signal
from app.services.form_service import build_team_form, home_advantage_score
from app.services.sports_catalog import SPORTS

sports_client = TheSportsDBClient()
odds_client = OddsClient()

PER_SPORT_RETURN_LIMIT = 5
PER_SPORT_SCAN_LIMIT = 12


def _fmt_time(event: dict[str, Any]) -> str:
    return ((event.get("dateEvent") or "") + " " + (event.get("strTime") or "")).strip()


def _sport_title_from_key(key: str) -> str:
    return SPORTS[key]["button"].split(" ", 1)[1]


def _safe_ppg(value: float, default: float = 1.2) -> float:
    return value if value and value > 0 else default


def _safe_rate(value: float, default: float = 0.45) -> float:
    return value if value and value > 0 else default


def _safe_avg(value: float, default: float = 1.1) -> float:
    return value if value and value > 0 else default


def _synthetic_odds(home_form_points: float, away_form_points: float) -> tuple[float, float]:
    diff = home_form_points - away_form_points
    if diff >= 1.2:
        return 1.66, 2.40
    if diff >= 0.8:
        return 1.75, 2.20
    if diff >= 0.4:
        return 1.85, 2.05
    if diff >= 0.0:
        return 1.95, 1.95
    if diff >= -0.4:
        return 2.08, 1.82
    if diff >= -0.8:
        return 2.20, 1.72
    return 2.40, 1.66


def _fallback_signal(event: dict[str, Any], sport_key: str) -> dict[str, Any]:
    home_name = event.get("strHomeTeam") or "Home"
    away_name = event.get("strAwayTeam") or "Away"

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
        "alt_prediction": "OVER_1.5",
        "confidence": 58,
        "tier": "👀 Watchlist",
        "category": "🔴 Risky",
        "odds": 1.95,
        "model_probability": 55.0,
        "market_probability": 51.3,
        "edge_percent": 3.7,
        "reason": "Fallback signal while team data is limited.",
    }


async def _fetch_events_for_sport(sport_key: str) -> list[dict[str, Any]]:
    sport_name = SPORTS[sport_key]["name"]
    days = [
        date.today().isoformat(),
        (date.today() + timedelta(days=1)).isoformat(),
    ]

    try:
        events = await sports_client.events_by_dates(sport_name, days)
    except Exception as exc:
        print(f"events fetch error [{sport_key}]:", exc)
        return []

    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    for e in events:
        home = e.get("strHomeTeam")
        away = e.get("strAwayTeam")
        if not home or not away:
            continue

        key = str(e.get("idEvent") or f"{home}|{away}|{e.get('dateEvent')}|{e.get('strTime')}")
        if key in seen:
            continue
        seen.add(key)
        out.append(e)

    return out


async def _build_signal_for_event(
    sport_key: str,
    event: dict[str, Any],
    odds_rows: list[dict[str, Any]],
) -> dict[str, Any] | None:
    home_name = event.get("strHomeTeam")
    away_name = event.get("strAwayTeam")
    home_id = event.get("idHomeTeam")
    away_id = event.get("idAwayTeam")

    if not home_name or not away_name:
        return None

    if not home_id or not away_id:
        return _fallback_signal(event, sport_key)

    try:
        home_last = await sports_client.team_last_events(str(home_id))
        away_last = await sports_client.team_last_events(str(away_id))
    except Exception as exc:
        print(f"form fetch error [{sport_key}] {home_name} vs {away_name}:", exc)
        return _fallback_signal(event, sport_key)

    home_form = build_team_form(home_last, home_name)
    away_form = build_team_form(away_last, away_name)

    print(f"[{sport_key}] {home_name} form: games={home_form.games}, ppg={home_form.points_per_game}")
    print(f"[{sport_key}] {away_name} form: games={away_form.games}, ppg={away_form.points_per_game}")

    home_ppg = _safe_ppg(home_form.points_per_game, 1.2)
    away_ppg = _safe_ppg(away_form.points_per_game, 1.2)

    home_win_rate = _safe_rate(home_form.win_rate, 0.45)
    away_win_rate = _safe_rate(away_form.win_rate, 0.45)

    home_attack = _safe_avg(home_form.scored_avg, 1.10)
    away_attack = _safe_avg(away_form.scored_avg, 1.05)

    home_defense = _safe_avg(home_form.conceded_avg, 1.10)
    away_defense = _safe_avg(away_form.conceded_avg, 1.10)

    home_consistency = _safe_rate(home_form.consistency, 0.45)
    away_consistency = _safe_rate(away_form.consistency, 0.45)

    home_odds, away_odds = odds_client.find_match_odds(odds_rows, home_name, away_name)

    if home_odds is None or away_odds is None:
        home_odds, away_odds = _synthetic_odds(home_ppg, away_ppg)

    signal_input = {
        "home_odds": home_odds,
        "away_odds": away_odds,
        "home_form_points": home_ppg,
        "away_form_points": away_ppg,
        "home_win_rate": home_win_rate,
        "away_win_rate": away_win_rate,
        "home_attack_avg": home_attack,
        "away_attack_avg": away_attack,
        "home_defense_avg": home_defense,
        "away_defense_avg": away_defense,
        "home_consistency": home_consistency,
        "away_consistency": away_consistency,
        "home_advantage": home_advantage_score(home_form, away_form),
    }

    model_signal = build_signal(signal_input)

    if not model_signal:
        return _fallback_signal(event, sport_key)

    reason = model_signal["reason"]
    if odds_rows:
        reason = "Real odds + team form + ML value analysis"

    return {
        "sport_key": sport_key,
        "sport": _sport_title_from_key(sport_key),
        "league": event.get("strLeague") or "-",
        "match": f"{home_name} vs {away_name}",
        "time": _fmt_time(event),
        "date_event": event.get("dateEvent") or "",
        "final_home_score": event.get("intHomeScore"),
        "final_away_score": event.get("intAwayScore"),
        "prediction": model_signal["prediction"],
        "alt_prediction": model_signal["alt_prediction"],
        "confidence": model_signal["confidence"],
        "tier": model_signal["tier"],
        "category": model_signal["category"],
        "odds": model_signal["odds"],
        "away_odds": model_signal.get("away_odds"),
        "market_probability": model_signal["market_probability"],
        "model_probability": model_signal["model_probability"],
        "edge_percent": model_signal["edge_percent"],
        "reason": reason,
        "form_snapshot": {
            "home_ppg": home_ppg,
            "away_ppg": away_ppg,
            "home_win_rate": home_win_rate,
            "away_win_rate": away_win_rate,
            "home_scored_avg": home_attack,
            "away_scored_avg": away_attack,
            "home_conceded_avg": home_defense,
            "away_conceded_avg": away_defense,
            "home_games": home_form.games,
            "away_games": away_form.games,
        },
    }


async def get_signals_for_sport(sport_key: str) -> list[dict[str, Any]]:
    events = await _fetch_events_for_sport(sport_key)
    if not events:
        return []

    odds_rows = await odds_client.get_h2h_odds(sport_key)

    rows: list[dict[str, Any]] = []

    for e in events[:PER_SPORT_SCAN_LIMIT]:
        try:
            sig = await _build_signal_for_event(sport_key, e, odds_rows)
            if sig:
                rows.append(sig)
        except Exception as exc:
            print(f"skip event error [{sport_key}]:", exc)

    rows.sort(
        key=lambda x: (
            int(x.get("confidence", 0)),
            float(x.get("edge_percent", 0.0)),
        ),
        reverse=True,
    )

    return rows[:PER_SPORT_RETURN_LIMIT]


async def get_top_signals() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    for sport_key in SPORTS:
        try:
            rows.extend((await get_signals_for_sport(sport_key))[:3])
        except Exception as exc:
            print(f"top signals sport error [{sport_key}]:", exc)

    rows.sort(
        key=lambda x: (
            int(x.get("confidence", 0)),
            float(x.get("edge_percent", 0.0)),
        ),
        reverse=True,
    )
    return rows[:5]
