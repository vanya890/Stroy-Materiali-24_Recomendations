from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from urllib.parse import urlencode

from ..http import ApiError, request_json


def _items_from(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [entry for entry in payload if isinstance(entry, dict)]
    if isinstance(payload, dict):
        for key in ("resources", "items", "results", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return [entry for entry in value if isinstance(entry, dict)]
    return []


def _first(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


class AvitoClient:
    """Read-only Avito Business API adapter using OAuth2 Client Credentials."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.base_url = str(config.get("api_base_url", "https://api.avito.ru")).rstrip("/")
        self.client_id = str(config.get("client_id", ""))
        self.client_secret = str(config.get("client_secret", ""))
        self.user_id = str(config.get("user_id", ""))
        self._token: str | None = None
        if not self.client_id or not self.client_secret:
            raise ApiError("AVITO_CLIENT_ID and AVITO_CLIENT_SECRET are required")

    def _get_token(self) -> str:
        payload = request_json(
            "POST",
            f"{self.base_url}/token",
            form_body={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
        )
        token = payload.get("access_token") if isinstance(payload, dict) else None
        if not token:
            raise ApiError("Avito OAuth response does not contain access_token")
        self._token = str(token)
        return self._token

    def _request(self, method: str, path: str, *, json_body: Any = None, query: dict[str, Any] | None = None) -> Any:
        token = self._token or self._get_token()
        url = f"{self.base_url}/{path.lstrip('/')}"
        if query:
            url = f"{url}?{urlencode(query)}"
        try:
            return request_json(
                method, url,
                headers={"Authorization": f"Bearer {token}", "User-Agent": "StroyMateriali24-Monitor/0.1"},
                json_body=json_body,
            )
        except ApiError as exc:
            if exc.status == 401:
                self._token = None
                return request_json(
                    method, url,
                    headers={"Authorization": f"Bearer {self._get_token()}", "User-Agent": "StroyMateriali24-Monitor/0.1"},
                    json_body=json_body,
                )
            raise

    def resolve_user_id(self) -> str:
        if self.user_id:
            return self.user_id
        profile = self._request("GET", "/core/v1/accounts/self")
        if isinstance(profile, dict):
            value = _first(profile, "id", "user_id", "userId")
            if value is not None:
                self.user_id = str(value)
        if not self.user_id:
            raise ApiError("Could not resolve Avito account ID; set AVITO_USER_ID")
        return self.user_id

    def fetch_items(self) -> list[dict[str, Any]]:
        page_size = int(self.config.get("page_size", 100))
        max_pages = int(self.config.get("max_pages", 20))
        items: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            payload = self._request(
                "GET", "/core/v1/items",
                query={"per_page": page_size, "page": page},
            )
            current = _items_from(payload)
            items.extend(current)
            if len(current) < page_size:
                break
        normalized = []
        for item in items:
            images = _first(item, "images", "image_urls", "pictures")
            if not isinstance(images, list):
                images = []
            attributes = _first(item, "attributes", "params", "characteristics")
            normalized.append({
                "id": _first(item, "id", "item_id", "itemId"),
                "title": _first(item, "title", "name"),
                "description": _first(item, "description", "text", "body"),
                "price": _first(item, "price"),
                "url": _first(item, "url", "item_url"),
                "status": _first(item, "status", "status_name"),
                "category": _first(item, "category", "category_name"),
                "images": images,
                "image_count": len(images),
                "attributes": attributes,
                "source": "avito",
            })
        return normalized

    def fetch_statistics(self, lookback_days: int) -> Any:
        user_id = self.resolve_user_id()
        today = date.today()
        date_from = (today - timedelta(days=max(1, lookback_days))).isoformat()
        date_to = today.isoformat()
        template = dict(self.config.get("stats_request", {}))
        request_body = {
            key: (value.replace("{date_from}", date_from).replace("{date_to}", date_to)
                  if isinstance(value, str) else value)
            for key, value in template.items()
        }
        request_body.setdefault("dateFrom", date_from)
        request_body.setdefault("dateTo", date_to)
        stats_path = str(self.config.get("stats_path", "/stats/v2/accounts/{user_id}/items"))
        stats_path = stats_path.format(user_id=user_id)
        return self._request("POST", stats_path, json_body=request_body)
