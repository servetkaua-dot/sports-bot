from __future__ import annotations
from dataclasses import dataclass

@dataclass
class TeamForm:
    games: int
    win_rate: float
    scored_avg: float
    conceded_avg: float
    recent_points: float

def build_form_from_events(events: list[dict], team_name: str) -> TeamForm:
    wins = 0
    scored = 0.0
    conceded = 0.0
    pts = 0.0
    count = 0
    for ev in events[:5]:
        home = ev.get("strHomeTeam")
        away = ev.get("strAwayTeam")
        hs = ev.get("intHomeScore")
        a_s = ev.get("intAwayScore")
        if hs is None or a_s is None:
            continue
        try:
            hs = float(hs); a_s = float(a_s)
        except Exception:
            continue
        if home == team_name:
            gf, ga = hs, a_s
        elif away == team_name:
            gf, ga = a_s, hs
        else:
            continue
        scored += gf; conceded += ga; count += 1
        if gf > ga:
            wins += 1; pts += 3
        elif gf == ga:
            pts += 1
    if count == 0:
        return TeamForm(0, 0.0, 0.0, 0.0, 0.0)
    return TeamForm(count, wins/count, scored/count, conceded/count, pts/count)

def score_match(home_form: TeamForm, away_form: TeamForm, sport_key: str) -> dict:
    form_edge = home_form.recent_points - away_form.recent_points
    attack_edge = home_form.scored_avg - away_form.conceded_avg
    defense_edge = away_form.scored_avg - home_form.conceded_avg
    win_rate_edge = home_form.win_rate - away_form.win_rate
    home_adv = 0.25
    score_total = (form_edge * 1.8) + (attack_edge * 1.2) - (defense_edge * 0.7) + (win_rate_edge * 1.4) + home_adv
    model_prob = max(0.40, min(0.88, 0.50 + score_total * 0.08))
    confidence = int(max(58, min(90, round(model_prob * 100))))
    alt = "OVER_1.5" if sport_key in {"football", "hockey", "baseball"} else "OVER"
    if model_prob >= 0.57:
        prediction = "HOME_WIN"
        reason = "Home side shows stronger recent form, better win rate and more stable balance."
    elif model_prob <= 0.46:
        prediction = "AWAY_WIN"
        model_prob = max(0.40, min(0.78, 1 - model_prob))
        confidence = int(max(58, min(90, round(model_prob * 100))))
        reason = "Away side looks stronger on recent output and consistency."
    else:
        prediction = alt
        reason = "Side edge is not strong enough, so the safer total market is preferred."
    return {
        "prediction": prediction,
        "alt_prediction": alt,
        "confidence": confidence,
        "score_total": round(score_total, 3),
        "model_prob": round(model_prob, 4),
        "expected_total": round(home_form.scored_avg + away_form.scored_avg, 2),
        "reason": reason,
    }
