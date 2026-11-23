from __future__ import annotations

import urllib.error
from collections import Counter
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlsplit

from ..http import ApiError


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _child_text(element: ET.Element, *names: str) -> str | None:
    wanted = {name.lower() for name in names}
    for child in element.iter():
        if child is element:
            continue
        if _local_name(child.tag) in wanted and child.text and child.text.strip():
            return child.text.strip()
    return None


def _texts(element: ET.Element, name: str) -> list[str]:
    return [
        child.text.strip()
        for child in element.iter()
        if child is not element and _local_name(child.tag) == name.lower()
        and child.text and child.text.strip()
    ]


class ShopFeedClient:
    """Read-only XML/YML feed reader for InSales marketplace exports."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.url = str(config.get("feed_url", "")).strip()
        if not self.url:
            raise ApiError("STORE_FEED_URL is not configured")
        parsed = urlsplit(self.url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ApiError("Store feed URL must be an absolute HTTPS URL")
        self.timeout = int(config.get("feed_timeout", 45))
        self.max_bytes = int(config.get("feed_max_bytes", 50_000_000))

    def fetch_products(self) -> list[dict[str, Any]]:
        request = urllib.request.Request(
            self.url,
            headers={
                "Accept": "application/xml,text/xml,application/rss+xml,*/*",
                "User-Agent": "StroyMateriali24-Monitor/0.1",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                raw = response.read(self.max_bytes + 1)
        except urllib.error.HTTPError as exc:
            raise ApiError(f"Store feed returned HTTP {exc.code}", exc.code) from None
        except (urllib.error.URLError, TimeoutError):
            raise ApiError("Could not download store XML feed") from None

        if len(raw) > self.max_bytes:
            raise ApiError(f"Store feed exceeds configured limit ({self.max_bytes} bytes)")
        if not raw.strip():
            raise ApiError("Store feed is empty")
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            raise ApiError("Store feed is not valid XML") from None

        offers = [node for node in root.iter() if _local_name(node.tag) == "offer"]
        # InSales may expose a Google Merchant / RSS 2.0 feed instead of YML <offer> nodes.
        if not offers:
            offers = [
                node for node in root.iter()
                if _local_name(node.tag) == "item"
                and (_child_text(node, "title", "name") or _child_text(node, "id", "g:id"))
            ]
        if not offers:
            tag_counts = Counter(_local_name(node.tag) for node in root.iter())
            structure = ", ".join(f"{tag}={count}" for tag, count in tag_counts.most_common(18))
            root_children = ", ".join(_local_name(node.tag) for node in list(root)[:12]) or "(none)"
            raise ApiError(
                "XML is valid but contains neither YML <offer> nor RSS <item> products; "
                f"root=<{_local_name(root.tag)}>, direct children=[{root_children}], "
                f"tag counts=[{structure}], content type: {content_type or 'unknown'}. "
                "Inspect the InSales export template."
            )

        products: list[dict[str, Any]] = []
        for offer in offers:
            pictures = []
            for image_tag in ("picture", "image", "image_link", "additional_image_link"):
                pictures.extend(_texts(offer, image_tag))
            # Preserve order while removing duplicate image URLs.
            pictures = list(dict.fromkeys(pictures))
            title = _child_text(offer, "name", "model", "title")
            product_id = offer.attrib.get("id") or offer.attrib.get("group_id") or _child_text(
                offer, "id", "vendorCode", "sku", "mpn", "gtin"
            )
            url = _child_text(offer, "url", "link")
            description = _child_text(offer, "description", "shortDescription", "short_description")
            price = _child_text(offer, "price")
            category = _child_text(offer, "categoryId", "category", "product_type", "google_product_category")
            sku = _child_text(offer, "vendorCode", "sku", "mpn", "gtin")
            available = offer.attrib.get("available") or _child_text(offer, "available", "availability")
            products.append({
                "id": product_id or f"feed-{len(products) + 1}",
                "title": title or "",
                "description": description or "",
                "price": price,
                "images": pictures,
                "image_count": len(pictures),
                "url": url,
                "status": available,
                "category": category,
                "sku": sku,
                "source": "store",
            })
        return products
