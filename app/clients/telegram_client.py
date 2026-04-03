from __future__ import annotations
import httpx
from app.config import settings

class TelegramClient:
    def __init__(self) -> None:
        self.base_url = f"https://api.telegram.org/bot{settings.telegram_bot_token}"

    async def send_message(self, text: str, chat_id=None, reply_markup=None) -> None:
        payload = {"chat_id": chat_id, "text": text}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        async with httpx.AsyncClient(timeout=30) as client:
            await client.post(f"{self.base_url}/sendMessage", json=payload)

    async def get_updates(self, offset=None, timeout=20):
        params = {"timeout": timeout}
        if offset is not None:
            params["offset"] = offset
        async with httpx.AsyncClient(timeout=timeout + 10) as client:
            r = await client.get(f"{self.base_url}/getUpdates", params=params)
            r.raise_for_status()
            return r.json().get("result", [])

    async def set_commands(self, commands):
        async with httpx.AsyncClient(timeout=30) as client:
            await client.post(f"{self.base_url}/setMyCommands", json={"commands": commands})
