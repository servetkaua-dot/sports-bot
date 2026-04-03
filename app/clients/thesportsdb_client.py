from __future__ import annotations
import asyncio, httpx
from app.config import settings

class TheSportsDBClient:
    async def _get(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{settings.thesportsdb_base_url.rstrip('/')}/{settings.thesportsdb_api_key}/{endpoint}"
        for _ in range(3):
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    r = await client.get(url, params=params)
                if r.status_code == 429:
                    await asyncio.sleep(2)
                    continue
                r.raise_for_status()
                return r.json()
            except Exception:
                await asyncio.sleep(1)
        return {}

    async def events_by_dates(self, sport_name: str, dates: list[str]) -> list[dict]:
        rows = []
        for d in dates:
            data = await self._get("eventsday.php", {"d": d, "s": sport_name})
            rows.extend(data.get("events", []) or [])
            await asyncio.sleep(0.4)
        return rows

    async def team_last_events(self, team_id: str) -> list[dict]:
        data = await self._get("eventslast.php", {"id": team_id})
        return data.get("results", []) or []
