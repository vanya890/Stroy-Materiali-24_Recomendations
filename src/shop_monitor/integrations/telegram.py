from __future__ import annotations

from typing import Any

from ..http import ApiError, request_json


def send_message(bot_token: str, chat_id: str, text: str) -> dict[str, Any]:
    if not bot_token or not chat_id:
        raise ApiError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    # Telegram message limit is 4096 characters. Keep a safety margin.
    chunks = [text[index:index + 3900] for index in range(0, len(text), 3900)] or ["Пустой отчёт."]
    result: dict[str, Any] = {}
    for chunk in chunks:
        result = request_json("POST", url, json_body={"chat_id": chat_id, "text": chunk, "disable_web_page_preview": True})
        if not isinstance(result, dict) or not result.get("ok"):
            raise ApiError("Telegram API did not confirm message delivery")
    return result
