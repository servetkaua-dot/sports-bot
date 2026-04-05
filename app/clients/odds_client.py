from __future__ import annotations

import os
from typing import Any

import httpx


class OddsClient:
    BASE_URL = "https://api.the-odds-api.com/v4"

    SPORT_MAP = {
        "football": "soccer",
        "basketball": "basketball",
        "hockey": "icehockey",
        "tennis": "tennis",
        "baseball": "baseball",
        "volleyball": "soccer",  # fallback, если для волейбола нет coverage
    }

    def __init__(self) -> None:
        self.api_key = os.getenv("ODDS_API_KEY", "").strip()

    async def get_h2h_odds(self, sport_key: str) -> list[dict[str, Any]]:
        if not self.api_key:
            return []

        remote_sport = self.SPORT_MAP.get(sport_key)
        if not remote_sport:
            return []

        url = f"{self.BASE_URL}/sports/{remote_sport}/odds"
        params = {
            "apiKey": self.api_key,
            "regions": "eu,uk,us",
            "markets": "h2h",
            "oddsFormat": "decimal",
        }

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                return data if isinstance(data, list) else []
        except Exception as exc:
            print(f"odds fetch error [{sport_key}]:", exc)
            return []

    @staticmethod
    def extract_best_h2h(match: dict[str, Any], home_name: str, away_name: str) -> tuple[float | None, float | None]:
        best_home = None
        best_away = None

        for bookmaker in match.get("bookmakers", []):
            for market in bookmaker.get("markets", []):
                if market.get("key") != "h2h":
                    continue
                for outcome in market.get("outcomes", []):
                    name = outcome.get("name")
                    price = outcome.get("price")
                    if not price:
                        continue
                    if name == home_name:
                        if best_home is None or price > best_home:
                            best_home = float(price)
                    elif name == away_name:
                        if best_away is None or price > best_away:
                            best_away = float(price)

        return best_home, best_away

    @staticmethod
    def find_match_odds(odds_rows: list[dict[str, Any]], home_name: str, away_name: str) -> tuple[float | None, float | None]:
        for row in odds_rows:
            if row.get("home_team") == home_name and row.get("away_team") == away_name:
                return OddsClient.extract_best_h2h(row, home_name, away_name)
        return None, None
