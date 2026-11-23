# Разработка

## Локальный запуск

Требуется Python 3.11 или новее.

```bash
python -m pip install -e ".[test]"
python -m compileall -q src tests
python -m pytest -q
python -m shop_monitor doctor
python -m shop_monitor demo
```

## Конфигурация GitHub Actions

Реальные учётные данные добавляются только в **Settings → Secrets and variables → Actions**.

Обязательные секреты для Авито:
- `AVITO_CLIENT_ID`
- `AVITO_CLIENT_SECRET`

Для Telegram:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Для сайта:
- `STORE_API_BASE_URL`
- `STORE_API_TOKEN` (только если API сайта требует авторизацию)

Переменные:
- `AVITO_ENABLED=true`
- `STORE_ENABLED=true`

Перед включением магазина необходимо проверить endpoint каталога, схему ответа и JSON-пути товара в `config/settings.example.toml`. Не подставляйте URL сайта в `STORE_API_BASE_URL`, если на нём нет подходящего API endpoint.

## Проверка workflow

- **CI** запускает компиляцию, тесты и проверку CLI при изменениях кода.
- **Store and Avito Monitor** запускается ежедневно и вручную из вкладки Actions.
- История сохраняется в отдельной ветке `monitoring-data`; отчёт каждого запуска прикладывается как artifact.
- Первый запуск мониторинга без доступов покажет диагностику неподключённых источников. Это не означает, что реальные данные уже собираются.

## Принципы изменений

Интеграции по умолчанию работают только на чтение. Не добавляйте операции изменения товаров или объявлений без отдельного согласования API-контракта, безопасного режима и тестов.
