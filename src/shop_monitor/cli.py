from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import load_config
from .http import ApiError
from .integrations.avito import AvitoClient
from .integrations.shop_feed import ShopFeedClient
from .integrations.shop_rest import ShopRestClient
from .integrations.telegram import send_message
from .quality import evaluate_products
from .recommendations import build_recommendations, normalize_avito_stats, recommendation_key
from .storage import load_state, report_markdown, save_report, save_state


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Мониторинг товаров магазина и объявлений Авито")
    parser.add_argument("command", choices=["run", "doctor", "demo"], nargs="?", default="run")
    parser.add_argument("--source", choices=["all", "store", "avito"], default="all")
    parser.add_argument("--notify", action="store_true", help="Отправить отчёт в Telegram")
    parser.add_argument("--config", default=None, help="Путь к settings.toml")
    parser.add_argument("--data-dir", default=None, help="Путь к каталогу результатов")
    return parser


def _doctor(config: dict[str, Any]) -> int:
    checks = {
        "STORE_FEED_URL": bool(config["store"].get("feed_url")),
        "STORE_API_BASE_URL (legacy REST)": bool(config["store"].get("base_url")),
        "STORE_API_TOKEN": bool(config["store"].get("token")),
        "AVITO_CLIENT_ID": bool(config["avito"].get("client_id")),
        "AVITO_CLIENT_SECRET": bool(config["avito"].get("client_secret")),
        "AVITO_USER_ID (optional)": bool(config["avito"].get("user_id")),
        "TELEGRAM_BOT_TOKEN": bool(config["telegram"].get("bot_token")),
        "TELEGRAM_CHAT_ID": bool(config["telegram"].get("chat_id")),
    }
    print("Проверка конфигурации (значения секретов не выводятся):")
    for name, present in checks.items():
        print(f"{'OK' if present else 'MISSING'}  {name}")
    print("STORE adapter: enabled" if config["store"].get("enabled") else "STORE adapter: disabled")
    print("AVITO adapter: enabled" if config["avito"].get("enabled") else "AVITO adapter: disabled")
    return 0


def _run_demo(config: dict[str, Any], data_dir: str) -> int:
    products = [
        {"id": "demo-1", "title": "Пенопласт ПСБ-С", "description": "Короткое описание", "price": 1200, "image_count": 1, "url": None, "source": "store"},
        {"id": "demo-2", "title": "Пенофол", "description": "Подробное описание" * 8, "price": 890, "image_count": 3, "url": None, "source": "store"},
    ]
    findings = evaluate_products(products, config.get("quality", {}))
    recommendations = build_recommendations(findings, [], config.get("monitoring", {}))
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": ["demo"], "store_products_count": len(products),
        "avito_items_count": 0, "recommendations": recommendations, "warnings": [],
    }
    save_report(data_dir, report)
    print(report_markdown(report))
    return 0


def run_monitor(config: dict[str, Any], source: str, notify: bool, data_dir: str) -> int:
    previous_state = load_state(data_dir)
    warnings: list[str] = []
    notices: list[str] = []
    sources: list[str] = []
    products: list[dict[str, Any]] = []
    avito_items: list[dict[str, Any]] = []
    avito_stats: list[dict[str, Any]] = []
    freshness = {
        "store": "not_requested",
        "avito_items": "not_requested",
        "avito_stats": "not_requested",
    }

    if source in {"all", "store"}:
        if config["store"].get("enabled"):
            try:
                if config["store"].get("feed_url"):
                    products = ShopFeedClient(config["store"]).fetch_products()
                else:
                    products = ShopRestClient(config["store"]).fetch_products()
                sources.append("store")
                freshness["store"] = "fresh"
            except ApiError as exc:
                warnings.append(f"Магазин: {exc}")
                freshness["store"] = "error"
        else:
            notices.append("Магазин не подключён: настройте STORE_FEED_URL или REST API.")
            freshness["store"] = "not_configured"

    if source in {"all", "avito"}:
        if config["avito"].get("enabled"):
            try:
                client = AvitoClient(config["avito"])
            except ApiError as exc:
                warnings.append(f"Авито: {exc}")
                freshness["avito_items"] = "error"
                freshness["avito_stats"] = "error"
            else:
                try:
                    avito_items = client.fetch_items()
                    sources.append("avito_items")
                    freshness["avito_items"] = "fresh"
                except ApiError as exc:
                    warnings.append(f"Авито, список объявлений: {exc}")
                    freshness["avito_items"] = "error"
                try:
                    avito_stats_payload = client.fetch_statistics(int(config["monitoring"].get("lookback_days", 7)))
                    avito_stats = normalize_avito_stats(avito_stats_payload)
                    sources.append("avito_stats")
                    freshness["avito_stats"] = "fresh"
                except ApiError as exc:
                    warnings.append(f"Авито, статистика: {exc}")
                    freshness["avito_stats"] = "error"
        else:
            notices.append("Авито не подключено: добавьте AVITO_CLIENT_ID и AVITO_CLIENT_SECRET.")
            freshness["avito_items"] = "not_configured"
            freshness["avito_stats"] = "not_configured"

    # Do not interpret a failed or unrequested source as resolved. Retain its
    # last successful snapshot and mark it stale/not requested in the report.
    if freshness["store"] != "fresh":
        products = previous_state.get("store_products", [])
    if freshness["avito_items"] != "fresh":
        avito_items = previous_state.get("avito_items", [])
    if freshness["avito_stats"] != "fresh":
        avito_stats = previous_state.get("avito_stats", [])

    findings = evaluate_products(products, config.get("quality", {}))
    recommendations = build_recommendations(findings, avito_stats, config.get("monitoring", {}))
    previous_keys = set(previous_state.get("active_recommendation_keys", []))
    current_keys = {recommendation_key(item) for item in recommendations}
    fresh_recommendation_sources = {
        source_name for source_name, status in (
            ("store", freshness["store"]),
            ("avito", freshness["avito_stats"]),
        ) if status == "fresh"
    }
    new_recommendations = [
        item for item in recommendations
        if recommendation_key(item) not in previous_keys and item.get("source") in fresh_recommendation_sources
    ]
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": sources,
        "freshness": freshness,
        "store_products_count": len(products),
        "avito_items_count": len(avito_items),
        "avito_stats_count": len(avito_stats),
        "recommendations": recommendations,
        "new_recommendations": new_recommendations,
        "warnings": warnings,
        "notices": notices,
    }
    state = {
        "generated_at": report["generated_at"],
        "store_products": products,
        "avito_items": avito_items,
        "avito_stats": avito_stats,
        "recommendations": recommendations,
        "active_recommendation_keys": sorted(current_keys),
    }
    if sources:
        save_state(data_dir, state)
    save_report(data_dir, report)
    markdown = report_markdown(report)
    print(markdown)
    if warnings:
        print("\nНекоторые API-источники не удалось обновить. Последний успешный снимок сохранён.", file=sys.stderr)
    if notify:
        telegram = config.get("telegram", {})
        if not telegram.get("bot_token") or not telegram.get("chat_id"):
            print("Telegram не отправлен: TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID не настроены.", file=sys.stderr)
        else:
            try:
                # Always send a report when explicitly requested. On the first
                # run after configuration, all recommendations may already be
                # present in history, so a new-recommendations-only gate would
                # silently suppress the very first delivery confirmation.
                selected_recommendations = new_recommendations or recommendations
                ranked_notifications = sorted(
                    selected_recommendations,
                    key=lambda item: {"high": 0, "medium": 1, "low": 2}.get(
                        str(item.get("severity", "low")).lower(), 3
                    ),
                )
                notification_report = {
                    **report,
                    "recommendations": ranked_notifications[:20],
                }
                if not new_recommendations:
                    notification_report["notices"] = [
                        *notification_report.get("notices", []),
                        "Новых рекомендаций с прошлого запуска нет. Ниже показаны текущие активные рекомендации.",
                    ]
                if len(ranked_notifications) > 20:
                    notification_report["notices"] = [
                        *notification_report.get("notices", []),
                        f"В Telegram показаны 20 наиболее приоритетных рекомендаций из {len(ranked_notifications)}. Полный список находится в отчёте GitHub Actions.",
                    ]
                send_message(telegram["bot_token"], telegram["chat_id"], report_markdown(notification_report))
                print(
                    f"Telegram: отчёт отправлен; новых рекомендаций: {len(new_recommendations)}, "
                    f"показано: {min(len(ranked_notifications), 20)}."
                )
            except ApiError as exc:
                print(f"Telegram: ошибка отправки ({exc}).", file=sys.stderr)
                return 1
    return 0 if sources or not warnings else 2


def main() -> int:
    args = _parser().parse_args()
    try:
        config = load_config(args.config)
        data_dir = args.data_dir or str(config["monitoring"].get("data_dir", "data"))
        if args.command == "doctor":
            return _doctor(config)
        if args.command == "demo":
            return _run_demo(config, data_dir)
        return run_monitor(config, args.source, args.notify, data_dir)
    except (ApiError, OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
