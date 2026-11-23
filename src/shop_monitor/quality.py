from __future__ import annotations

import re
from typing import Any


def _number(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        normalized = str(value).replace(" ", "").replace(",", ".")
        match = re.search(r"[-+]?[0-9]+(?:[.][0-9]+)?", normalized)
        return float(match.group(0)) if match else None
    except (TypeError, ValueError):
        return None


def evaluate_products(products: list[dict[str, Any]], rules: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    min_description = int(rules.get("minimum_description_length", 80))
    min_images = int(rules.get("minimum_images", 2))

    for product in products:
        product_id = str(product.get("id") or "unknown")
        title = str(product.get("title") or "").strip()
        description = str(product.get("description") or "").strip()
        images = product.get("images")
        image_count = product.get("image_count")
        if image_count is None:
            image_count = len(images) if isinstance(images, list) else (1 if images else 0)
        price = _number(product.get("price"))
        common = {
            "source": product.get("source", "store"),
            "item_id": product_id,
            "title": title or f"Товар {product_id}",
            "url": product.get("url"),
        }
        if rules.get("require_title", True) and not title:
            findings.append({**common, "severity": "high", "code": "missing_title", "message": "Не заполнено название товара.", "recommendation": "Добавить точное и понятное название с основными характеристиками."})
        if len(description) < min_description:
            findings.append({**common, "severity": "medium", "code": "short_description", "message": f"Описание содержит {len(description)} символов; минимум по правилу проекта — {min_description}.", "recommendation": "Дополнить описание назначением, материалом, размерами, совместимостью и условиями продажи только подтверждёнными данными."})
        if int(image_count or 0) < min_images:
            findings.append({**common, "severity": "medium", "code": "few_images", "message": f"Изображений: {int(image_count or 0)}; ориентир — не менее {min_images}.", "recommendation": "Добавить фотографии товара, упаковки и важных деталей. Не использовать изображения, не соответствующие товару."})
        if rules.get("require_price", True) and (price is None or price <= 0):
            findings.append({**common, "severity": "high", "code": "invalid_price", "message": "Цена отсутствует, не распознана или не положительна.", "recommendation": "Проверить цену и валюту в источнике данных."})
    return findings
