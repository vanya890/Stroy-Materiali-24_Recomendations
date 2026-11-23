# Архитектура

- `integrations/shop_rest.py` — read-only адаптер каталога магазина с настраиваемым JSON field mapping.
- `integrations/avito.py` — OAuth2 Client Credentials, чтение профиля, списка объявлений и статистики Авито.
- `quality.py` — проверка полноты карточек товара по настраиваемым правилам.
- `recommendations.py` — правила конверсии Авито и нормализация статистики.
- `integrations/telegram.py` — отправка отчётов через Telegram Bot API.
- `storage.py` — JSON snapshot и отчёты.
- `.github/workflows/monitor.yml` — ежедневный запуск и запуск вручную; история сохраняется в отдельную ветку.
- `.github/workflows/ci.yml` — unit-тесты и smoke test CLI.

Первый этап не изменяет данные на сайте или Авито. Публикация/редактирование товара, изменение цены, продвижение и сообщения покупателям требуют отдельных операций, scopes и подтверждения перед включением.
