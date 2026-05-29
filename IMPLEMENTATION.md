# Описание решения

## Соответствие кейсу

| Требование | Реализация |
|------------|------------|
| Почасовой отчёт 09:00–20:00 МСК | `SchedulerService` + cron |
| ПРО-лицензии и групповые ВКС | `TrueConfApi.get_server_load()` |
| Уведомление о новой запланированной конференции | Опрос API + `ConferenceService` |
| Команды `/статус`, `/конференции`, `/стоп`, `/старт`, `/помощь` | `handlers/commands.py` |
| TrueConf-стек | Chatbot Connector + REST API v4 |

## Форматирование сообщений

Клиент TrueConf на тестовом стенде показывал литеральные `<br />` при Markdown/HTML.  
**Решение:** единый сервис `messenger.py`, режим `parseMode=text`, переносы только через `\n`.

## Масштабирование

- Новая команда: `Command` enum + ветка в `_dispatch` + текст в `core/texts.py`
- Новый фоновый job: метод в `SchedulerService`
- Новый источник данных: метод в `clients/api.py`

## Ограничения

- `GET /licenses/pro` может возвращать 500 — резервный подсчёт по участникам групповых ВКС
- Бот должен работать постоянно (процесс/service)

## Веб-панель

- FastAPI + статический SPA (`bot/web/static/`)
- Общий `ApplicationContainer` — те же `MonitoringService`, `ConferenceService`, `DashboardService`
- `TrueConfApi`: отдельный `httpx.AsyncClient` на каждый asyncio event loop (`run_all`: бот + uvicorn)
- `SyncNotifier`: потокобезопасный счётчик (не `asyncio.Event`) для SSE между loop’ами
- `GET /api/sync` — единый снимок данных; SSE (`GET /api/events`) — обновление ~3 с
- `bot_state.json` с блокировкой и `state_revision` — синхронизация бота и веба
- Mobile-first CSS (grid → 1 колонка на узких экранах)
- Запуск: `run_web.py` или `run_all.py` (рекомендуется)

## Тесты

См. [TEST_PLAN.md](TEST_PLAN.md) и каталог `tests/`.
