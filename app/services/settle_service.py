from __future__ import annotations
from datetime import datetime, timedelta
from app.services.cache_service import load_history, save_history

def _parse_match_time(value: str):
    if not value:
        return None
    patterns = ["%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"]
    for p in patterns:
        try:
            return datetime.strptime(value, p)
        except Exception:
            pass
    return None

def settle_finished_predictions() -> int:
    history = load_history()
    updated = 0
    now = datetime.utcnow()
    for item in history:
        if item.get("status") != "pending":
            continue
        dt = _parse_match_time(str(item.get("time", "")))
        if dt is None or now < dt + timedelta(hours=2):
            continue
        hs = item.get("final_home_score")
        aw = item.get("final_away_score")
        if hs is None or aw is None:
            continue
        try:
            hs = float(hs); aw = float(aw)
        except Exception:
            continue
        actual = "HOME_WIN" if hs > aw else "AWAY_WIN" if aw > hs else "DRAW"
        pred = str(item.get("prediction", "")).upper()
        item["result"] = actual
        item["status"] = "win" if pred == actual else "lose"
        updated += 1
    if updated:
        save_history(history)
    return updated
