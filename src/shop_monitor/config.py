from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any


DEFAULT_CONFIG = Path("config/settings.toml")
EXAMPLE_CONFIG = Path("config/settings.example.toml")


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path or os.getenv("MONITOR_CONFIG", DEFAULT_CONFIG))
    if not config_path.exists():
        config_path = EXAMPLE_CONFIG
    with config_path.open("rb") as file:
        config = tomllib.load(file)

    store = config.setdefault("store", {})
    avito = config.setdefault("avito", {})
    monitoring = config.setdefault("monitoring", {})
    quality = config.setdefault("quality", {})

    store["base_url"] = os.getenv("STORE_API_BASE_URL", store.get("base_url", "")).rstrip("/")
    store["token"] = os.getenv("STORE_API_TOKEN", "")
    store["feed_url"] = os.getenv("STORE_FEED_URL", store.get("feed_url", ""))
    store["enabled"] = _env_bool("STORE_ENABLED", bool(store["feed_url"] or store["base_url"]))

    avito["client_id"] = os.getenv("AVITO_CLIENT_ID", "")
    avito["client_secret"] = os.getenv("AVITO_CLIENT_SECRET", "")
    avito["user_id"] = os.getenv("AVITO_USER_ID", avito.get("user_id", ""))
    avito["enabled"] = _env_bool(
        "AVITO_ENABLED", bool(avito["client_id"] and avito["client_secret"])
    )

    telegram = config.setdefault("telegram", {})
    telegram["bot_token"] = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram["chat_id"] = os.getenv("TELEGRAM_CHAT_ID", "")

    monitoring["data_dir"] = os.getenv("MONITOR_DATA_DIR", monitoring.get("data_dir", "data"))
    monitoring["lookback_days"] = int(os.getenv("LOOKBACK_DAYS", monitoring.get("lookback_days", 7)))

    return config
