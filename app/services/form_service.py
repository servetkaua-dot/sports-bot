from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TeamForm:
    games: int
    wins: int
    draws: int
    losses: int
    points_per_game: float
    win_rate: float
    scored_avg: float
    conceded_avg: float
    consistency: float
    home_games: int
    away_games: int


def _to_int(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except Exception:
        return None


def build_team_form(events: list[dict[str, Any]], team_name: str) -> TeamForm:
    wins = draws = losses = 0
    scored = conceded = 0
    home_games = away_games = 0
    valid = 0
    result_series: list[int] = []

    for ev in events[:5]:
        home = ev.get("strHomeTeam")
        away = ev.get("strAwayTeam")
        hs = _to_int(ev.get("intHomeScore"))
        aw = _to_int(ev.get("intAwayScore"))

        if hs is None or aw is None:
            continue
        if home != team_name and away != team_name:
            continue

        is_home = home == team_name
        if is_home:
            home_games += 1
            team_scored = hs
            team_conceded = aw
        else:
            away_games += 1
            team_scored = aw
            team_conceded = hs

        scored += team_scored
        conceded += team_conceded
        valid += 1

        if team_scored > team_conceded:
            wins += 1
            result_series.append(1)
        elif team_scored == team_conceded:
            draws += 1
            result_series.append(0)
        else:
            losses += 1
            result_series.append(-1)

    if valid == 0:
        return TeamForm(0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0)

    total_points = wins * 3 + draws
    points_per_game = total_points / valid
    win_rate = wins / valid
    scored_avg = scored / valid
    conceded_avg = conceded / valid

    mean_val = sum(result_series) / len(result_series)
    variance = sum((x - mean_val) ** 2 for x in result_series) / len(result_series)
    consistency = max(0.0, 1.0 - variance / 2.0)

    return TeamForm(
        games=valid,
        wins=wins,
        draws=draws,
        losses=losses,
        points_per_game=round(points_per_game, 3),
        win_rate=round(win_rate, 3),
        scored_avg=round(scored_avg, 3),
        conceded_avg=round(conceded_avg, 3),
        consistency=round(consistency, 3),
        home_games=home_games,
        away_games=away_games,
    )


def home_advantage_score(home_form: TeamForm, away_form: TeamForm) -> float:
    score = 0.0
    if home_form.home_games >= 2:
        score += 0.35
    if away_form.away_games >= 2:
        score += 0.15
    return round(score, 3)
