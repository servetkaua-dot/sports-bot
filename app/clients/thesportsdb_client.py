import requests


class TheSportsDBClient:
    BASE_URL = "https://www.thesportsdb.com/api/v1/json/3"

    async def events_by_dates(self, sport_name, dates):
        events = []

        for d in dates:
            url = f"{self.BASE_URL}/eventsday.php?d={d}&s={sport_name}"
            try:
                r = requests.get(url, timeout=10)
                data = r.json()
                if data and data.get("events"):
                    events.extend(data["events"])
            except:
                continue

        return events

    async def team_last_events(self, team_id):
        url = f"{self.BASE_URL}/eventslast.php?id={team_id}"
        try:
            r = requests.get(url, timeout=10)
            data = r.json()
            return data.get("results", []) if data else []
        except:
            return []