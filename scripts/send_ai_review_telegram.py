from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if len(sys.argv) > 1:
        report_path = Path(sys.argv[1])
    else:
        candidates = []
        for path in Path("ai-reviews").glob("*.json"):
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
                candidates.append((str(item.get("generated_at") or ""), path))
            except (OSError, json.JSONDecodeError):
                continue
        if not candidates:
            raise SystemExit("No AI review JSON reports found.")
        report_path = max(candidates, key=lambda item: (item[0], item[1].name))[1]
    if not token or not chat_id:
        raise SystemExit("Telegram credentials are not configured.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    source = report.get("source", {})
    metrics = report.get("metrics", {})
    findings = report.get("recommendations", [])
    content_reviews = report.get("product_reviews", [])
    lines = [
        "🤖 AI-анализ каталога Stroy Materiali 24",
        f"Дата: {report.get('generated_at', '—')}",
        f"Снимок: {source.get('snapshot_generated_at', '—')}",
        f"Товаров: {source.get('store_products', '—')} · объявлений Авито: {source.get('avito_ads', '—')}",
        f"AI-рекомендаций: {len(findings)}",
        f"Готовых описаний для копирования: {len(content_reviews)}",
        "",
    ]
    for index, item in enumerate(findings[:12], 1):
        lines.extend([
            f"{index}. [{str(item.get('severity', 'low')).upper()}] {item.get('title', 'Рекомендация')}",
            item.get("message", ""),
            f"Действие: {item.get('action', '')}",
        ])
        examples = item.get("examples") or []
        for example in examples[:2]:
            if not isinstance(example, dict):
                continue
            label = example.get("title") or example.get("family") or example.get("item_id")
            if label:
                lines.append(f"• {label}" + (f" (ID {example['item_id']})" if example.get("item_id") else ""))
            if example.get("url"):
                lines.append(str(example["url"]))
        lines.append("")
    if content_reviews:
        lines.extend(["", "✍️ Готовые редакции карточек:"])
        for item in content_reviews[:8]:
            lines.append(f"• {item.get('recommended_title') or item.get('title', 'Товар')} (ID {item.get('item_id', '—')})")
        if len(content_reviews) > 8:
            lines.append(f"Ещё готовых описаний: {len(content_reviews) - 8}.")
        lines.append("Полные тексты, SEO-поля и кнопки копирования доступны в панели.")
    if len(findings) > 12:
        lines.append(f"Ещё рекомендаций: {len(findings) - 12}. Полный список на GitHub Pages.")
    lines.extend(["", "Панель: https://vanya890.github.io/Stroy-Materiali-24_Recomendations/"])
    message = "\n".join(lines)
    chunks = [message[i:i + 3900] for i in range(0, len(message), 3900)] or [message]
    for chunk in chunks:
        body = urlencode({"chat_id": chat_id, "text": chunk, "disable_web_page_preview": "true"}).encode()
        request = Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body, method="POST")
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not result.get("ok"):
            raise RuntimeError("Telegram API did not confirm message delivery.")
    print(f"Telegram confirmed delivery of {len(chunks)} AI review message(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
