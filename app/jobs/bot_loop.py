from __future__ import annotations
import asyncio
from typing import Any
from app.clients.telegram_client import TelegramClient
from app.services.cache_service import load_cache
from app.services.stats_service import save_predictions, render_stats_message

MAIN_KEYBOARD: dict[str, Any] = {
    "keyboard": [
        [{"text": "⚽ Football"}, {"text": "🏀 Basketball"}],
        [{"text": "🏒 Hockey"}, {"text": "🎾 Tennis"}],
        [{"text": "🏐 Volleyball"}, {"text": "⚾ Baseball"}],
        [{"text": "🔥 Top Signals"}, {"text": "📊 Stats"}],
    ],
    "resize_keyboard": True,
    "persistent": True,
}

def norm(text: str) -> str:
    return (text or "").strip().lower()

def _format_item(item: dict[str, Any], index: int | None = None) -> str:
    prefix = f"{index}) " if index is not None else ""
    return (
        f"{prefix}{item.get('match', '-')}\n"
        f"Sport: {item.get('sport', '-')}\n"
        f"League: {item.get('league', '-')}\n"
        f"Time: {item.get('time', '-')}\n"
        f"Signal: {item.get('prediction', '-')}\n"
        f"Alternative: {item.get('alt_prediction', '-')}\n"
        f"Model: {item.get('model_prob', '-') }%\n"
        f"Odds: {item.get('odds', '-')}\n"
        f"Market: {item.get('market_prob', '-') }%\n"
        f"Edge: {item.get('edge_percent', '-') }%\n"
        f"Confidence: {item.get('confidence', '-') }%\n"
        f"Category: {item.get('category', '-')}\n"
        f"Reason: {item.get('reason', '-')}\n"
    )

async def _send_from_cache(tg: TelegramClient, chat_id, sport_key: str | None = None, title: str = ""):
    cache = load_cache()
    items = cache.get("top_signals", []) if sport_key is None else (cache.get("sports", {}) or {}).get(sport_key, [])
    items = items or []
    if not items:
        await tg.send_message(f"No {title} available right now.", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        return
    save_predictions(items[:5])
    lines = [title + "\n"]
    for i, item in enumerate(items[:5], start=1):
        lines.append(_format_item(item, i))
    await tg.send_message("\n".join(lines), chat_id=chat_id, reply_markup=MAIN_KEYBOARD)

async def dispatch_message(tg: TelegramClient, message: dict[str, Any]) -> None:
    text = str(message.get("text", "") or "")
    chat_id = (message.get("chat") or {}).get("id")
    t = norm(text)
    if t in {"/start", "/menu", "menu"}:
        await tg.send_message("Choose a sport below 👇", chat_id=chat_id, reply_markup=MAIN_KEYBOARD); return
    if t in {"⚽ football", "football"}:
        await tg.send_message("Loading Football signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "football", "⚽ Football"); return
    if t in {"🏀 basketball", "basketball"}:
        await tg.send_message("Loading Basketball signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "basketball", "🏀 Basketball"); return
    if t in {"🏒 hockey", "hockey"}:
        await tg.send_message("Loading Hockey signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "hockey", "🏒 Hockey"); return
    if t in {"🎾 tennis", "tennis"}:
        await tg.send_message("Loading Tennis signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "tennis", "🎾 Tennis"); return
    if t in {"🏐 volleyball", "volleyball"}:
        await tg.send_message("Loading Volleyball signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "volleyball", "🏐 Volleyball"); return
    if t in {"⚾ baseball", "baseball"}:
        await tg.send_message("Loading Baseball signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, "baseball", "⚾ Baseball"); return
    if t in {"🔥 top signals", "top signals"}:
        await tg.send_message("Loading Top Signals...", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)
        await _send_from_cache(tg, chat_id, None, "🔥 Top Signals"); return
    if t in {"📊 stats", "stats"}:
        await tg.send_message(render_stats_message(), chat_id=chat_id, reply_markup=MAIN_KEYBOARD); return
    await tg.send_message("Choose a sport below 👇", chat_id=chat_id, reply_markup=MAIN_KEYBOARD)

async def main() -> None:
    tg = TelegramClient()
    offset = None
    try:
        await tg.set_commands([{"command": "start", "description": "Start bot"}])
    except Exception as e:
        print("set_commands error:", e)
    while True:
        try:
            updates = await tg.get_updates(offset=offset, timeout=20)
            for update in updates:
                offset = int(update["update_id"]) + 1
                if "message" in update:
                    await dispatch_message(tg, update["message"])
        except Exception as e:
            print("bot_loop error:", e)
            await asyncio.sleep(3)

if __name__ == "__main__":
    asyncio.run(main())
