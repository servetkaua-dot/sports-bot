from __future__ import annotations
from app.services.cache_service import load_history, save_history

def save_predictions(items: list[dict]) -> None:
    history = load_history()
    existing_keys = {f"{x.get('sport')}|{x.get('match')}|{x.get('time')}|{x.get('prediction')}" for x in history}
    for item in items:
        key = f"{item.get('sport')}|{item.get('match')}|{item.get('time')}|{item.get('prediction')}"
        if key in existing_keys:
            continue
        history.append({
            "sport": item.get("sport", ""),
            "match": item.get("match", ""),
            "league": item.get("league", ""),
            "time": item.get("time", ""),
            "prediction": item.get("prediction", ""),
            "alt_prediction": item.get("alt_prediction", ""),
            "confidence": item.get("confidence", 0),
            "category": item.get("category", "🟡 Standard"),
            "status": "pending",
            "result": "",
            "date_event": item.get("date_event", ""),
            "final_home_score": item.get("final_home_score"),
            "final_away_score": item.get("final_away_score"),
        })
    save_history(history)

def render_stats_message() -> str:
    history = load_history()
    if not history:
        return "📊 Stats\n\nNo stats yet."
    total = len(history)
    wins = sum(1 for x in history if x.get("status") == "win")
    losses = sum(1 for x in history if x.get("status") == "lose")
    pending = sum(1 for x in history if x.get("status") == "pending")
    decided = wins + losses
    win_rate = round((wins / decided) * 100, 1) if decided else 0.0
    def bucket(prefix: str):
        items = [x for x in history if str(x.get("category", "")).startswith(prefix)]
        w = sum(1 for x in items if x.get("status") == "win")
        l = sum(1 for x in items if x.get("status") == "lose")
        d = w + l
        rate = round((w / d) * 100, 1) if d else 0.0
        return len(items), w, l, rate
    elite_total, elite_w, elite_l, elite_rate = bucket("💎")
    strong_total, strong_w, strong_l, strong_rate = bucket("🔥")
    watch_total, watch_w, watch_l, watch_rate = bucket("👀")
    return (
        "📊 Stats\n\n"
        f"Total signals: {total}\n"
        f"Wins: {wins}\n"
        f"Losses: {losses}\n"
        f"Pending: {pending}\n"
        f"Win rate: {win_rate}%\n\n"
        f"💎 VIP Elite: {elite_w}/{elite_w + elite_l} ({elite_rate}%) | total: {elite_total}\n"
        f"🔥 VIP Strong: {strong_w}/{strong_w + strong_l} ({strong_rate}%) | total: {strong_total}\n"
        f"👀 Watchlist: {watch_w}/{watch_w + watch_l} ({watch_rate}%) | total: {watch_total}"
    )
