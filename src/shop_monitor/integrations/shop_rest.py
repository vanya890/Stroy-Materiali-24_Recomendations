from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from ..http import ApiError, get_path, request_json


def _as_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [entry for entry in value if isinstance(entry, dict)]
    if isinstance(value, dict):
        for key in ("items", "products", "results", "data", "resources"):
            candidate = value.get(key)
            if isinstance(candidate, list):
                return [entry for entry in candidate if isinstance(entry, dict)]
    return []


def _image_count(images: Any) -> int:
    if isinstance(images, list):
        return len([image for image in images if image])
    if isinstance(images, str):
        return 1 if images.strip() else 0
    return 0


class ShopRestClient:
    """Generic read-only JSON REST adapter; endpoint mapping is CMS-specific."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.base_url = str(config.get("base_url", "")).rstrip("/")
        self.token = str(config.get("token", ""))
        if not self.base_url:
            raise ApiError("STORE_API_BASE_URL is not configured")

    def fetch_products(self) -> list[dict[str, Any]]:
        path = str(self.config.get("items_path", "/api/products"))
        response_key = self.config.get("response_key", "items")
        page_parameter = self.config.get("page_parameter", "page")
        page_size_parameter = self.config.get("page_size_parameter", "limit")
        page_size = int(self.config.get("page_size", 100))
        max_pages = int(self.config.get("max_pages", 20))
        field_map = self.config.get("field_map", {})
        headers = {"User-Agent": "StroyMateriali24-Monitor/0.1"}
        if self.token:
            headers[str(self.config.get("auth_header", "Authorization"))] = (
                f"{self.config.get('auth_scheme', 'Bearer')} {self.token}".strip()
            )

        products: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            query = {}
            if page_parameter:
                query[str(page_parameter)] = page
            if page_size_parameter:
                query[str(page_size_parameter)] = page_size
            url = f"{self.base_url}/{path.lstrip('/')}"
            if query:
                url = f"{url}?{urlencode(query)}"
            payload = request_json("GET", url, headers=headers)
            raw_items = _as_list(get_path(payload, response_key))
            if not raw_items:
                raw_items = _as_list(payload)
            for raw in raw_items:
                product = {
                    "id": get_path(raw, field_map.get("id", "id")),
                    "title": get_path(raw, field_map.get("title", "title")),
                    "description": get_path(raw, field_map.get("description", "description")),
                    "price": get_path(raw, field_map.get("price", "price")),
                    "images": get_path(raw, field_map.get("images", "images")),
                    "url": get_path(raw, field_map.get("url", "url")),
                    "status": get_path(raw, field_map.get("status", "status")),
                    "category": get_path(raw, field_map.get("category", "category")),
                    "sku": get_path(raw, field_map.get("sku", "sku")),
                }
                product["image_count"] = _image_count(product["images"])
                product["source"] = "store"
                products.append(product)
            if len(raw_items) < page_size:
                break
        return products
