# Экспорт аналитики сайта для GitHub Pages

## Назначение

Локальный проект `WebsiteAnalyticsMCP` получает данные из Google Search Console, Яндекс Вебмастера и Метрики, Bing Webmaster Tools и Microsoft Clarity. Для публикации используется отдельный нормализованный файл в ветке `monitoring-data`:

`data/website-analytics.json`

После изменения этого файла workflow **Deploy public dashboard** пересобирает GitHub Pages. Публичная страница: [Аналитика сайта](https://vanya890.github.io/Stroy-Materiali-24_Recomendations/website-analytics.html).

## Контракт данных

Все поля необязательны, кроме того, что массивы должны содержать объекты. Пример:

```json
{
  "generated_at": "2026-12-02T12:00:00Z",
  "period": "Последние 28 дней",
  "sources": [
    {"id": "gsc", "name": "Google Search Console", "status": "ok", "updated_at": "2026-12-02T12:00:00Z"},
    {"id": "yandex_metrika", "name": "Яндекс Метрика", "status": "ok", "updated_at": "2026-12-02T12:00:00Z"}
  ],
  "metrics": {
    "clicks": 1200,
    "impressions": 34000,
    "ctr": 3.53,
    "position": 8.4,
    "visits": 5100,
    "users": 4200,
    "sessions": 4800,
    "conversions": 37
  },
  "top_queries": [
    {"query": "пенопласт 50 мм", "clicks": 42, "impressions": 900, "ctr": 4.67, "position": 5.2}
  ],
  "top_pages": [
    {"url": "https://stroy-materiali-24.ru/catalog/foam", "clicks": 42, "impressions": 900, "ctr": 4.67, "position": 5.2, "visits": 120}
  ],
  "recommendations": [
    {"source": "gsc", "severity": "high", "title": "Низкий CTR страницы", "message": "Страница получает показы, но мало кликов.", "recommendation": "Проверить title и description.", "url": "https://stroy-materiali-24.ru/catalog/foam"}
  ],
  "notes": ["Метрики разных систем не суммируются."]
}
```

## Безопасность

- В Pages передаётся только allowlist из `scripts/build_public_site.py`.
- OAuth-токены, API-ключи, cookies, необработанные ответы API и произвольные поля отбрасываются.
- Ссылки принимаются только с HTTPS.
- В массивы включается ограниченное число записей; текстовые поля ограничены по длине.
- Не помещать в экспорт данные посетителей, идентификаторы сессий, IP-адреса, e-mail и содержимое записей Clarity.
- Не выгружать сами записи сессий Clarity. Для рекомендаций использовать только агрегированные показатели и безопасные сводки.

## Автоматический цикл

1. Локальный сборщик использует существующие авторизации WebsiteAnalyticsMCP на компьютере пользователя.
2. Сборщик нормализует результаты в контракт выше и записывает временный JSON.
3. После проверки allowlist обновляется `data/website-analytics.json` в ветке `monitoring-data`.
4. Push в эту ветку запускает Pages workflow; workflow читает JSON, повторно применяет allowlist и публикует обновлённую панель.

**Важно:** локальный MCP-шлюз пока является read-only прокси инструментов и сам по себе не создаёт такой экспорт и не запускает расписание. До реализации локального сборщика/публикатора страница покажет пустые значения. Нельзя считать отсутствие данных нулевыми показателями.
