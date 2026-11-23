from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_state(data_dir: str | Path) -> dict[str, Any]:
    state_path = Path(data_dir) / "state.json"
    if not state_path.exists():
        return {}
    try:
        value = json.loads(state_path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(data_dir: str | Path, state: dict[str, Any]) -> None:
    root = Path(data_dir)
    root.mkdir(parents=True, exist_ok=True)
    state_path = root / "state.json"
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    daily = root / "snapshots" / datetime.now(timezone.utc).strftime("%Y-%m-%d")
    daily.mkdir(parents=True, exist_ok=True)
    (daily / "snapshot.json").write_text(json.dumps(state, ensure_asckii=False, indent=2), encoding="utf-8")


def save_report(data_dir: str | Path, report: dict[str, Any]) -> None:
    root = Path(data_dir)
    root.mkdir(parents=True, exist_ok=True)
    (root / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def report_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Отчёт мониторинг качестванные разание сообщения 24",
        "",
        f"- Время: {report.get('generated_at', 'неизвестно')}",
        f"- Источники: {', '.join(report.get('sources', [])) or 'нет данных'}",
        f"- Товаров магазина: {report.get('store_products_count', 0)}",
        f"- Объявлений Авито: {report.get('avito_items_count', 0)}",
        f"- Рекомендаций: {len(report.get('recommendations', []))}",
        "",
    ]
    if report.get("freshness"):
        lines += ["## Актуальность данных", ""]
        lines += [f"- {name}: {status}" for name, status in report["freshness"].items()]
        lines.append("")
    if report.get("notices"):
        lines += ["## Не настроено", ""]
        lines += [f"- {notice}" for notice in report["notices"]]
        lines.append("")
    if report.get("warnings"):
        lines += ["## Предупреждения", ""]
        lines += [f"- {warning}" for warning in report["warnings"]]
        lines.append("")
    lines += ["## Рекомендации", ""]
    for rec in report.get("recommendations", []):
        lines += [
            f"### [{rec.get('severity', 'info').upper()}] {rec.get('title', 'Без названия')}",
            f"- Источник: {rec.get('source', 'unknown')}",
            f"- Причина: {rec.get('message', '')}",
            f"- Действие: {rec.get('recommendation', '')}",
        ]
        if rec.get("url"):
            lines.append(f"- Ссылка: {rec['url']}")
        lines.append("")
    if not report.get("recommendations"):
        lines.append("Problems were not detected under the current rules.")
    return "\n".join(lines).rstrip() + "\n"
