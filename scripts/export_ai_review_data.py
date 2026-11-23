from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _clean(value: Any, limit: int = 12000) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return str(value).strip()[:limit]


def _product(row: dict[str, Any]) -> dict[str, Any]:
    images = row.get("images") if isinstance(row.get("images"), list) else []
    attributes = row.get("attributes", row.get("params", row.get("characteristics", [])))
    return {
        "id": _clean(row.get("id"), 120),
        "title": _clean(row.get("title"), 500),
        "description": _clean(row.get("description"), 12000),
        "price": _clean(row.get("price"), 100),
        "url": _clean(row.get("url"), 2000),
        "category": _clean(row.get("category"), 300),
        "sku": _clean(row.get("sku"), 150),
        "status": _clean(row.get("status"), 100),
        "image_count": int(row.get("image_count") or len(images)),
        "images": [_clean(x, 2000) for x in images[:20]],
        "attributes": attributes if isinstance(attributes, (dict, list)) else _clean(attributes),
        "source": "store",
    }


def _avito(row: dict[str, Any]) -> dict[str, Any]:
    images = row.get("images") if isinstance(row.get("images"), list) else []
    attributes = row.get("attributes", row.get("params", row.get("characteristics", [])))
    return {
        "id": _clean(row.get("id"), 120),
        "title": _clean(row.get("title"), 500),
        "description": _clean(row.get("description"), 12000),
        "price": _clean(row.get("price"), 100),
        "url": _clean(row.get("url"), 2000),
        "category": _clean(row.get("category"), 300),
        "status": _clean(row.get("status"), 100),
        "image_count": int(row.get("image_count") or len(images)),
        "attributes": attributes if isinstance(attributes, (dict, list)) else _clean(attributes),
        "source": "avito",
    }


def export(state_path: Path, request_path: Path | None, output: Path) -> dict[str, Any]:
    if not state_path.exists():
        raise SystemExit(f"Monitoring state not found: {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise SystemExit("Monitoring state must be a JSON object")
    request: dict[str, Any] = {}
    if request_path and request_path.exists():
        loaded = json.loads(request_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            request = loaded

    store = state.get("store_products", [])
    avito = state.get("avito_items", [])
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "snapshot_generated_at": state.get("generated_at"),
        "request": {
            "task": _clean(request.get("task") or "Analyze product and Avito listing content"),
            "scope": _clean(request.get("scope") or "all"),
            "focus": _clean(request.get("focus") or ""),
        },
        "counts": {
            "store_products": len(store) if isinstance(store, list) else 0,
            "avito_items": len(avito) if isinstance(avito, list) else 0,
        },
        "store_products": [_product(x) for x in store if isinstance(x, dict)],
        "avito_items": [_avito(x) for x in avito if isinstance(x, dict)],
        "limitations": [
            "Only fields present in the saved monitoring snapshot are exported.",
            "Avito descriptions or characteristics may be absent if the Avito API adapter did not return them.",
            "No credentials, OAuth tokens, raw API payloads, or private account settings are exported.",
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "review-input.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = [
        "# AI review input",
        "",
        f"- Snapshot: {payload['snapshot_generated_at'] or 'unknown'}",
        f"- Products: {payload['counts']['store_products']}",
        f"- Avito ads: {payload['counts']['avito_items']}",
        f"- Task: {payload['request']['task']}",
        "",
        "The full structured input is in `review-input.json`.",
    ]
    (output / "README.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(
        f"Exported {payload['counts']['store_products']} store products and "
        f"{payload['counts']['avito_items']} Avito ads. Credentials and raw API payloads excluded."
    )
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Export safe product content for an on-demand ChatGPT review")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--output", type=Path, default=Path("review-input"))
    args = parser.parse_args()
    export(args.state, args.request, args.output)


if __name__ == "__main__":
    main()
