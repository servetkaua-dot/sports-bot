from __future__ import annotations
from app.services.signal_service import get_signals_for_sport, get_top_signals
from app.services.cache_service import save_cache
from app.services.sports_catalog import SPORTS

async def refresh_cache_once() -> None:
    payload = {"sports": {}, "top_signals": []}
    for sport_key in SPORTS:
        payload["sports"][sport_key] = await get_signals_for_sport(sport_key)
    payload["top_signals"] = await get_top_signals()
    save_cache(payload)
