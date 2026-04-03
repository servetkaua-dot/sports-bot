from __future__ import annotations
import asyncio, difflib, httpx
from app.config import settings
from app.services.sports_catalog import SPORTS

class OddsService:
    async def fetch_sport_odds(self, sport_key: str) -> list[dict]:
        if not settings.enable_real_odds or not settings.odds_api_key:
            return []
        params = {"apiKey": settings.odds_api_key, "regions": "eu,us", "markets": "h2h", "oddsFormat": "decimal"}
        url = f"{settings.odds_api_base_url.rstrip('/')}/sports/{SPORTS[sport_key]['odds_key']}/odds"
        for _ in range(2):
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    r = await client.get(url, params=params)
                if r.status_code == 429:
                    await asyncio.sleep(3)
                    continue
                if r.status_code >= 400:
                    return []
                return r.json()
            except Exception:
                await asyncio.sleep(1)
        return []

    def match_event_odds(self, match_name: str, event_time: str, odds_rows: list[dict]) -> float | None:
        left = match_name.lower()
        best_score = 0.0
        best_odds = None
        for row in odds_rows:
            home = str(row.get("home_team", ""))
            away = str(row.get("away_team", ""))
            combined = f"{home} vs {away}".lower()
            s = difflib.SequenceMatcher(None, left, combined).ratio()
            if s > best_score:
                best_score = s
                bookmakers = row.get("bookmakers") or []
                if bookmakers:
                    markets = bookmakers[0].get("markets") or []
                    if markets:
                        outcomes = markets[0].get("outcomes") or []
                        for out in outcomes:
                            if str(out.get("name", "")).lower() == home.lower():
                                best_odds = out.get("price")
                                break
                        if best_odds is None and outcomes:
                            best_odds = outcomes[0].get("price")
        return float(best_odds) if best_odds else None

def synthetic_odds_from_model_prob(model_prob: float) -> float:
    fair = 1 / max(0.05, min(0.95, model_prob))
    return round(fair * 1.08, 2)
