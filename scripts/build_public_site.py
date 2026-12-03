from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


def text(value: Any, limit: int = 500) -> str:
    if value is None:
        return ""
    value = html.unescape(re.sub(r"<[^>]*>", " ", str(value)))
    return re.sub(r"\s+", " ", value).strip()[:limit]


def safe_url(value: Any) -> str | None:
    candidate = str(value or "").strip()
    parsed = urlsplit(candidate)
    if parsed.scheme == "https" and parsed.netloc:
        return candidate[:2000]
    return None


def number(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(str(value).replace(" ", "").replace(",", ".").replace(" RUB", "").replace(" ₽", ""))
    except (TypeError, ValueError):
        return None


def total(stats: list[dict[str, Any]], key: str) -> float:
    return round(sum(number(row.get(key)) or 0 for row in stats), 2)


def safe_product(row: dict[str, Any]) -> dict[str, Any]:
    images = row.get("images") if isinstance(row.get("images"), list) else []
    return {
        "id": text(row.get("id"), 100),
        "title": text(row.get("title"), 300) or "Без названия",
        "price": text(row.get("price"), 80),
        "url": safe_url(row.get("url")),
        "category": text(row.get("category"), 160),
        "status": text(row.get("status"), 80),
        "sku": text(row.get("sku"), 100),
        "description": text(row.get("description"), 320),
        "image": safe_url(images[0]) if images else None,
        "image_count": int(row.get("image_count") or len(images)),
    }


def safe_avito(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": text(row.get("id"), 100),
        "title": text(row.get("title"), 300) or "Без названия",
        "price": text(row.get("price"), 80),
        "url": safe_url(row.get("url")),
        "category": text(row.get("category"), 160),
        "status": text(row.get("status"), 80),
    }


def safe_recommendation(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "source": "avito" if row.get("source") == "avito" else "store",
        "item_id": text(row.get("item_id"), 100),
        "title": text(row.get("title"), 300) or "Без названия",
        "url": safe_url(row.get("url")),
        "severity": row.get("severity") if row.get("severity") in {"high", "medium", "low"} else "low",
        "code": text(row.get("code"), 100),
        "message": text(row.get("message"), 500),
        "recommendation": text(row.get("recommendation"), 700),
    }


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def safe_content_review(row: dict[str, Any]) -> dict[str, Any]:
    """Expose only public, copy-ready editorial fields from an AI review."""
    def clean_markdown(value: Any, limit: int = 20000) -> str:
        raw = str(value or "").replace("\\r\\n", "\\n").replace("\\r", "\\n")
        raw = re.sub(r"<\\s*(script|style|iframe|object)[^>]*>.*?<\\s*/\\s*\\1\\s*>", "", raw, flags=re.I | re.S)
        raw = re.sub(r"<[^>]*>", "", raw)
        return raw.strip()[:limit]

    gaps = row.get("factual_gaps") if isinstance(row.get("factual_gaps"), list) else []
    terms = row.get("search_terms") if isinstance(row.get("search_terms"), list) else []
    aliases = row.get("search_aliases") if isinstance(row.get("search_aliases"), list) else []
    return {
        "item_id": text(row.get("item_id"), 100),
        "title": text(row.get("title"), 300),
        "url": safe_url(row.get("url")),
        "severity": row.get("severity") if row.get("severity") in {"high", "medium", "low"} else "medium",
        "audit_summary": text(row.get("audit_summary"), 1200),
        "strengths": [text(x, 300) for x in row.get("strengths", [])[:8] if x] if isinstance(row.get("strengths"), list) else [],
        "issues": [text(x, 500) for x in row.get("issues", [])[:12] if x] if isinstance(row.get("issues"), list) else [],
        "factual_gaps": [text(x, 400) for x in gaps[:12] if x],
        "original_title": text(row.get("original_title"), 300),
        "original_description": clean_markdown(row.get("original_description"), 12000),
        "recommended_title": text(row.get("recommended_title"), 300),
        "alternative_titles": [text(x, 300) for x in row.get("alternative_titles", [])[:12] if x] if isinstance(row.get("alternative_titles"), list) else [],
        "description_markdown": clean_markdown(row.get("description_markdown"), 20000),
        "meta_title": text(row.get("meta_title"), 300),
        "meta_description": text(row.get("meta_description"), 500),
        "search_terms": [text(x, 120) for x in terms[:30] if x],
        "search_aliases": [text(x, 120) for x in aliases[:30] if x],
        "editorial_notes": text(row.get("editorial_notes"), 1200),
        "confidence": row.get("confidence") if row.get("confidence") in {"high", "medium", "low"} else "medium",
    }


def load_latest_ai_review() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    candidates = []
    for path in Path("ai-reviews").glob("*.json"):
        review = load_json(path)
        candidates.append((str(review.get("generated_at") or ""), path.name, path, review))
    if not candidates:
        return {}, [], []
    _, _, report_path, review = max(candidates, key=lambda item: (item[0], item[1]))
    recommendations: list[dict[str, Any]] = []
    for finding in review.get("recommendations", []):
        if not isinstance(finding, dict):
            continue
        examples = finding.get("examples") if isinstance(finding.get("examples"), list) else []
        source = "avito" if finding.get("scope") == "avito" else "store"
        for example in examples or [{}]:
            if not isinstance(example, dict):
                continue
            title = text(example.get("title") or example.get("family") or finding.get("title"), 300)
            recommendations.append({
                "source": "ai",
                "item_source": source,
                "item_id": text(example.get("item_id"), 100),
                "title": title or "AI-рекомендация",
                "url": safe_url(example.get("url")),
                "severity": finding.get("severity") if finding.get("severity") in {"high", "medium", "low"} else "low",
                "code": text(finding.get("id"), 100),
                "message": text(finding.get("message"), 500),
                "recommendation": text(finding.get("action"), 700),
            })
    content_reviews = [
        safe_content_review(row)
        for row in review.get("product_reviews", [])
        if isinstance(row, dict) and row.get("description_markdown")
    ]
    return {
        "generated_at": text(review.get("generated_at"), 80),
        "source": review.get("source", {}),
        "metrics": review.get("metrics", {}),
        "recommendations_count": len(recommendations),
        "content_reviews_count": len(content_reviews),
        "report_file": report_path.name,
    }, recommendations, content_reviews



def safe_website_analytics(data_dir: Path) -> dict[str, Any]:
    """Build a strict public allowlist for Search Console, Yandex, Bing and Clarity."""
    raw = load_json(data_dir / "website-analytics.json")
    if not raw:
        return {}

    def rows(key: str, fields: tuple[str, ...], limit: int) -> list[dict[str, Any]]:
        source = raw.get(key) if isinstance(raw.get(key), list) else []
        result = []
        for row in source[:limit]:
            if not isinstance(row, dict):
                continue
            item: dict[str, Any] = {}
            for field in fields:
                value = row.get(field)
                if field == "url":
                    item[field] = safe_url(value)
                elif field in {"clicks", "impressions", "visits", "users", "sessions", "conversions"}:
                    item[field] = number(value)
                elif field in {"ctr", "position", "bounce_rate", "avg_duration"}:
                    item[field] = number(value)
                else:
                    item[field] = text(value, 700)
            result.append(item)
        return result

    metrics_raw = raw.get("metrics") if isinstance(raw.get("metrics"), dict) else {}
    metrics = {}
    for key in ("clicks", "impressions", "ctr", "position", "visits", "users", "sessions", "conversions"):
        metrics[key] = number(metrics_raw.get(key))
    sources = []
    for row in (raw.get("sources") if isinstance(raw.get("sources"), list) else [])[:12]:
        if not isinstance(row, dict):
            continue
        sources.append({
            "id": text(row.get("id"), 40),
            "name": text(row.get("name"), 100),
            "status": text(row.get("status"), 40),
            "updated_at": text(row.get("updated_at"), 80),
        })
    recommendations = []
    for row in (raw.get("recommendations") if isinstance(raw.get("recommendations"), list) else [])[:200]:
        if not isinstance(row, dict):
            continue
        severity = row.get("severity") if row.get("severity") in {"high", "medium", "low"} else "low"
        recommendations.append({
            "source": text(row.get("source"), 40),
            "severity": severity,
            "title": text(row.get("title"), 300),
            "message": text(row.get("message"), 700),
            "recommendation": text(row.get("recommendation"), 1000),
            "url": safe_url(row.get("url")),
        })
    return {
        "generated_at": text(raw.get("generated_at"), 80),
        "period": text(raw.get("period"), 100),
        "sources": sources,
        "metrics": metrics,
        "top_queries": rows("top_queries", ("query", "clicks", "impressions", "ctr", "position"), 100),
        "top_pages": rows("top_pages", ("url", "clicks", "impressions", "ctr", "position", "visits", "users"), 100),
        "recommendations": recommendations,
        "notes": [text(x, 500) for x in raw.get("notes", [])[:20] if x] if isinstance(raw.get("notes"), list) else [],
    }


def build(data_dir: Path) -> dict[str, Any]:
    state = load_json(data_dir / "state.json")
    report = load_json(data_dir / "report.json")
    products_raw = state.get("store_products", [])
    avito_raw = state.get("avito_items", [])
    stats_raw = state.get("avito_stats", [])
    recs_raw = report.get("recommendations", state.get("recommendations", []))
    products = [safe_product(x) for x in products_raw if isinstance(x, dict)]
    avito_items = [safe_avito(x) for x in avito_raw if isinstance(x, dict)]
    stats = [x for x in stats_raw if isinstance(x, dict)]
    recommendations = [safe_recommendation(x) for x in recs_raw if isinstance(x, dict)]
    ai_review, ai_recommendations, ai_content_reviews = load_latest_ai_review()
    website_analytics = safe_website_analytics(data_dir)
    recommendations.extend(ai_recommendations)
    views, contacts = total(stats, "views"), total(stats, "contacts")
    metrics = {
        "views": views,
        "contacts": contacts,
        "favorites": total(stats, "favorites"),
        "impressions": total(stats, "impressions"),
        "conversion": round(contacts / views * 100, 2) if views else None,
    }

    history = []
    snapshots = data_dir / "snapshots"
    if snapshots.exists():
        for path in sorted(snapshots.glob("*/snapshot.json")):
            snapshot = load_json(path)
            snap_stats = [x for x in snapshot.get("avito_stats", []) if isinstance(x, dict)]
            history.append({
                "date": path.parent.name,
                "store_products": len(snapshot.get("store_products", [])),
                "avito_items": len(snapshot.get("avito_items", [])),
                "recommendations": len(snapshot.get("recommendations", [])),
                "views": total(snap_stats, "views"),
                "contacts": total(snap_stats, "contacts"),
            })

    return {
        "generated_at": report.get("generated_at") or state.get("generated_at"),
        "freshness": report.get("freshness", {}),
        "ai_review": ai_review,
        "website_analytics": website_analytics,
        "warnings_count": len(report.get("warnings", [])),
        "notices_count": len(report.get("notices", [])),
        "counts": {
            "store_products": len(products),
            "avito_items": len(avito_items),
            "avito_stats": len(stats),
            "recommendations": len(recommendations),
            "high": sum(x["severity"] == "high" for x in recommendations),
            "medium": sum(x["severity"] == "medium" for x in recommendations),
            "low": sum(x["severity"] == "low" for x in recommendations),
        },
        "metrics": metrics,
        "history": history,
        "recommendations": recommendations,
        "ai_content_reviews": ai_content_reviews,
        "products": products,
        "avito_items": avito_items,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("site/data.json"))
    args = parser.parse_args()
    payload = build(args.data_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"Public dashboard data generated: {payload['counts']['store_products']} products, "
        f"{payload['counts']['avito_items']} Avito ads, {payload['counts']['recommendations']} recommendations. "
        "Only allowlisted public fields are exported."
    )


if __name__ == "__main__":
    main()
