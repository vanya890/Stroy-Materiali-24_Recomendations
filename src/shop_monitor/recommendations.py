from __future__ import annotations

from typing import Any


def _as_number(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _find_metric(value: Any, names: set[str]) -> float | None:
    """Read metrics from both legacy key/value objects and Stats API v2 slugs."""
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in names:
                number = _as_number(child)
                if number is not None:
                    return number
            found = _find_metric(child, names)
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            if isinstance(child, dict):
                slug = child.get("slug", child.get("name", child.get("key")))
                if slug is not None and str(slug).lower() in names:
                    number = _as_number(child.get("value"))
                    if number is not None:
                        return number
            found = _find_metric(child, names)
            if found is not None:
                return found
    return None


def _item_id(row: dict[str, Any]) -> Any:
    for key in ("itemId", "item_id", "id"):
        if row.get(key) is not None:
            return row[key]
    # Grouped responses may nest the item dimension more than one level deep.
    for parent in ("dimensions", "dimension", "grouping", "entity", "item"):
        value = row.get(parent)
        if isinstance(value, dict):
            nested = _item_id(value)
            if nested is not None:
                return nested
    return None


def normalize_avito_stats(payload: Any) -> list[dict[str, Any]]:
    """Normalize Avito Stats API v2 groupings and the legacy v1 response shape."""
    candidates: Any = payload
    if isinstance(payload, dict):
        result = payload.get("result", payload)
        if isinstance(result, dict):
            candidates = result.get("groupings", result.get("items", result.get("data", [result])))
        else:
            candidates = result
    if isinstance(candidates, dict):
        candidates = candidates.get("items", candidates.get("data", [candidates]))
    if not isinstance(candidates, list):
        candidates = [candidates] if isinstance(candidates, dict) else []

    rows: list[dict[str, Any]] = []
    for row in candidates:
        if not isinstance(row, dict):
            continue
        item_id = _item_id(row)
        if item_id is None:
            continue
        rows.append({
            "id": str(item_id),
            "views": _find_metric(row, {"views", "uniqviews", "uniqueviews"}),
            "contacts": _find_metric(row, {"contacts", "uniqcontacts", "uniquecontacts"}),
            "favorites": _find_metric(row, {"favorites", "uniqfavorites", "uniquefavorites"}),
            "impressions": _find_metric(row, {"impressions"}),
            "raw_metrics": row,
        })
    return rows


def recommendation_key(recommendation: dict[str, Any]) -> str:
    """Stable identity used to avoid repeating an unchanged active alert."""
    return "|".join(str(recommendation.get(key, "")) for key in ("source", "item_id", "code"))


def build_recommendations(
    quality_findings: list[dict[str, Any]],
    avito_stats: list[dict[str, Any]],
    monitoring: dict[str, Any],
) -> list[dict[str, Any]]:
    recommendations = list(quality_findings)
    minimum_views = int(monitoring.get("minimum_views_for_conversion_alert", 30))
    low_conversion = float(monitoring.get("low_contact_conversion_percent", 1.0))

    for item in avito_stats:
        views = item.get("views")
        contacts = item.get("contacts")
        if views is None or contacts is None or views < minimum_views:
            continue
        conversion = (contacts / views * 100) if views else 0.0
        if conversion < low_conversion:
            recommendations.append({
                "source": "avito",
                "item_id": str(item.get("id", "unknown")),
                "title": f"Объявление Авито {item.get('id', 'unknown')}",
                "severity": "medium" if contacts else "high",
                "code": "low_contact_conversion",
                "message": f"За период: {views:g} просмотров и {contacts:g} контактов; конверсия {conversion:.2f}%.",
                "recommendation": "Проверить соответствие цены рынку, первые фотографии, заголовок, полноту характеристик и понятность условий доставки. Сравнивать одинаковые по длительности периоды.",
            })
    return recommendations
