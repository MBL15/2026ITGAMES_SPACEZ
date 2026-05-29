# Бот-помощник администратора TrueConf Server

Прототип для кейса **«Бот-помощник для администратора TrueConf Server»** (компания «ИнфраЛинк»): мониторинг нагрузки, оповещения о запланированных конференциях в мессенджере TrueConf Server и **веб-панель** с теми же данными в реальном времени.

| Компонент | Технология |
|-----------|------------|
| Мессенджер | [Chatbot Connector](https://trueconf.com/docs/chatbot-connector/) (`python-trueconf-bot`) |
| Данные сервера | [REST API TrueConf Server v4](https://trueconf.ru/docs/server-api/ru.html) |
| Планировщик | APScheduler |
| Веб | FastAPI + SPA (Server-Sent Events) |
| Python | **3.10+** (рекомендуется **3.12**) |

**Команда:** SpaceZ — веб оформлен в фирменном тёмном стиле с бирюзовыми акцентами.

---

## Содержание

1. [Что умеет решение](#что-умеет-решение)
2. [Быстрый старт (Windows)](#быстрый-старт-windows)
3. [Требования](#требования)
4. [Установка](#установка)
5. [Настройка `.env`](#настройка-env)
6. [Запуск](#запуск)
7. [Синхронизация бота и веба](#синхронизация-бота-и-веба)
8. [Команды бота](#команды-бота)
9. [Веб-панель](#веб-панель)
10. [REST API](#rest-api)
11. [Файлы данных](#файлы-данных)
12. [Тестирование](#тестирование)
13. [Устранение неполадок](#устранение-неполадок)
14. [Структура проекта](#структура-проекта)
15. [Дополнительные документы](#дополнительные-документы)

---

## Что умеет решение

### Соответствие кейсу

| Задача | Как реализовано |
|--------|-----------------|
| **Задача 1.** Почасовой отчёт 09:00–20:00 МСК (ПРО-лицензии + групповые ВКС) | `SchedulerService` — cron каждый час |
| **Задача 2.** Уведомление при создании запланированной конференции | Опрос REST API (`CONFERENCE_POLL_INTERVAL`, по умолчанию 10 с) |
| **Команды** `/статус`, `/конференции`, `/стоп`, `/старт`, `/помощь` | Русские и английские алиасы (`/status`, `/help`, …) |
| **≥ 3 команд + автоматика** | См. [TEST_PLAN.md](TEST_PLAN.md) |

### Два канала — одни данные

| Канал | Возможности |
|-------|-------------|
| **Мессенджер** | Команды, почасовые отчёты, push о новых конференциях |
| **Веб** | Метрики, списки конференций, вкл/выкл отчётов, live-обновление |

Оба канала используют один `ApplicationContainer` и один слой `TrueConfApi` — цифры и настройки не расходятся. В режиме `run_all.py` бот и веб работают в **разных event loop**, поэтому HTTP-клиент создаётся **отдельно для каждого цикла** (см. [Синхронизация](#синхронизация-бота-и-веба)).

---

## Быстрый старт (Windows)

```powershell
cd D:\TrueConfProject

# 1. Виртуальное окружение (один раз)
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Конфигурация
copy .env.example .env
# Отредактируйте .env в блокноте

# 3. Проверка API
.\.venv\Scripts\python.exe scripts\check_api.py

# 4. Запуск бота + веба (рекомендуется для демо)
.\.venv\Scripts\python.exe run_all.py
```

Откройте в браузере: **http://127.0.0.1:8080**  
В TrueConf Client напишите боту от имени администратора: `/помощь`

> **Важно:** всегда запускайте через `.\.venv\Scripts\python.exe`, а не просто `python` — иначе возможна ошибка `No module named 'trueconf'`.

---

## Требования

### ПО

| Компонент | Версия |
|-----------|--------|
| Python | **3.10+** (на 3.9 проект не запустится) |
| TrueConf Server | 5.5.x, HTTPS, REST API v4, Chatbot Connector |
| TrueConf Client | Для проверки сообщений бота (например 8.5.x) |

### Учётные записи на сервере

| Роль | Переменные `.env` | Назначение |
|------|-------------------|------------|
| **Бот** | `TRUECONF_BOT_LOGIN`, `TRUECONF_BOT_PASSWORD` | WebSocket Chatbot Connector |
| **Администратор** | `TRUECONF_ADMIN_LOGIN` | Получает отчёты и выполняет команды |
| **API** | `TRUECONF_API_TOKEN` | Bearer-токен REST API |

Администратор и бот — **разные** пользователи. Команды принимает только `TRUECONF_ADMIN_LOGIN`.

---

## Установка

### Шаг 1. Python и venv

```powershell
cd D:\TrueConfProject
py -3.12 -m venv .venv
```

Если `py -3.12` недоступен — установите [Python 3.12](https://www.python.org/downloads/) с галочкой «Add to PATH».

### Шаг 2. Зависимости

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Проверка:

```powershell
.\.venv\Scripts\python.exe -c "import trueconf; import fastapi; print('OK')"
```

### Шаг 3. Конфигурация

```powershell
copy .env.example .env
```

Заполните `.env` (см. [ниже](#настройка-env)).

### Шаг 4. Проверка API

```powershell
.\.venv\Scripts\python.exe scripts\check_api.py
```

Должны вывестись числа по ПРО-лицензиям и групповым ВКС без ошибки авторизации.

---

## Настройка `.env`

Скопируйте [.env.example](.env.example) в `.env`.

| Переменная | Обязательно | Описание | Пример |
|------------|:-----------:|----------|--------|
| `TRUECONF_SERVER` | Да | IP или хост **без** `https://` и `/` | `158.160.166.67` |
| `TRUECONF_HTTPS` | Нет | `true` / `false` | `true` |
| `TRUECONF_VERIFY_SSL` | Нет | Проверка SSL (на тестовом стенде часто `false`) | `false` |
| `TRUECONF_API_TOKEN` | Да* | Bearer-токен REST API | `...` |
| `TRUECONF_BOT_LOGIN` | Да** | Логин бота (Chatbot) | `bot2@example.com` |
| `TRUECONF_BOT_PASSWORD` | Да** | Пароль бота | `...` |
| `TRUECONF_ADMIN_LOGIN` | Да** | Логин администратора | `admin@example.com` |
| `BOT_STATE_FILE` | Нет | Путь к JSON состояния | `data/bot_state.json` |
| `CONFERENCE_POLL_INTERVAL` | Нет | Опрос новых конференций (сек) | `10` |
| `WEB_HOST` | Нет | `0.0.0.0` — доступ из сети | `0.0.0.0` |
| `WEB_PORT` | Нет | Порт веб-панели | `8080` |
| `WEB_DASHBOARD_TOKEN` | Нет | Секрет API; пусто = без авторизации | `` |

\* Нужен для бота и веба.  
\** Нужен для `run.py` и `run_all.py`.

### Где взять токен API

1. Панель TrueConf Server → API / OAuth2, или  
2. Web → Security → тестовый токен (зависит от версии стенда).

### Где создать бота

Учётная запись с включённым **Chatbot Connector** и паролем для библиотеки `python-trueconf-bot`.

---

## Запуск

### Главное правило

На Windows в PATH часто стоит **системный Python 3.9** раньше venv. Команда `python run_all.py` после `activate` может вызвать не тот интерпретатор.

**Всегда используйте:**

```powershell
.\.venv\Scripts\python.exe <скрипт>
```

или готовые `.bat` файлы в корне проекта.

### Режимы запуска

| Режим | Команда | Файл `.bat` | Когда использовать |
|-------|---------|-------------|-------------------|
| **Бот + веб** | `run_all.py` | `start_all.bat` | Демо, разработка, полная синхронизация |
| Только бот | `run.py` | `start_bot.bat` | Только мессенджер |
| Только веб | `run_web.py` | `start_web.bat` / `start_web.ps1` | Только панель |

#### Бот и веб вместе (рекомендуется)

```powershell
cd D:\TrueConfProject
.\.venv\Scripts\python.exe run_all.py
```

или двойной клик по `start_all.bat`.

- Веб: http://127.0.0.1:8080  
- В логах: подключение WebSocket и `Authenticated`

#### Только бот

```powershell
.\.venv\Scripts\python.exe run.py
```

**Только один экземпляр бота.** Второй процесс завершится из‑за `data/.bot.lock`.

#### Только веб

```powershell
.\.venv\Scripts\python.exe run_web.py
```

Планировщик (отчёты и опрос конференций) **не работает** — только отображение и переключатель отчётов.

### Активация venv (опционально)

```powershell
.\.venv\Scripts\Activate.ps1
python run_all.py
```

Если снова `ModuleNotFoundError` — вы не в venv, используйте полный путь к `python.exe`.

### Остановка

- В терминале: **Ctrl+C**
- Завершить все процессы бота:

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -match 'run\.py|run_all\.py|run_web\.py' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

**Не запускайте одновременно** `run.py` и `run_all.py` — получите два бота.

---

## Синхронизация бота и веба

### Как это устроено

```
┌──────────────────────────────────────────────────────────────┐
│                 ApplicationContainer (общий)                  │
│  BotState │ Dashboard │ SyncNotifier │ TrueConfApi           │
└────────────┬─────────────────────────────┬────────────────────┘
             │                             │
    ┌────────▼────────┐           ┌────────▼────────┐
    │ Бот (WebSocket) │           │ Веб (FastAPI)   │
    │ event loop #1   │           │ event loop #2   │
    │ httpx client #1 │           │ httpx client #2 │
    └────────┬────────┘           └────────┬────────┘
             │                             │
             └──────────────┬──────────────┘
                            ▼
                   data/bot_state.json
              (+ bot_state.json.lock при записи)
```

| Компонент | Назначение |
|-----------|------------|
| `TrueConfApi` | Отдельный `httpx.AsyncClient` на каждый asyncio event loop (бот / uvicorn) |
| `SyncNotifier` | Потокобезопасный счётчик изменений для SSE (без `asyncio.Event`) |
| `bot_state.json` | Общие настройки (`hourly_reports_enabled`, `state_revision`, …) |
| `GET /api/sync` | Единый снимок: метрики + все списки конференций |
| `GET /api/events` | SSE: обновление примерно каждые 3 с и при смене состояния |

| Тип данных | Источник | Обновление на вебе |
|------------|----------|-------------------|
| ПРО-лицензии, активные ВКС, списки конференций | REST API TrueConf | SSE `/api/events` (~3 с) |
| Вкл/выкл почасовых отчётов | `bot_state.json` | Через SSE после `/стоп`/`/старт` или переключателя на сайте |

### Режим `run_all.py` (рекомендуется)

Один процесс Python, **один** `ApplicationContainer` в памяти:

- бот — в главном потоке (`asyncio.run`);
- веб — в фоновом потоке (uvicorn), со **своим** event loop.

Так настроены и HTTP-клиент, и уведомления UI — без ошибки `bound to a different event loop`.

### Режим `run.py` + `run_web.py`

Два процесса, общий `data/bot_state.json` с файловой блокировкой. У каждого процесса свой контейнер и свой event loop. Веб подключается к `/api/events` и подхватывает изменения из бота за несколько секунд.

### Проверка синхронизации

1. Запустите `run_all.py`.
2. Откройте http://127.0.0.1:8080 — в статусе должно быть **«Синхронизация с ботом»**.
3. В боте: `/стоп` → переключатель отчётов на сайте выключится.
4. На сайте включите отчёты → бот снова шлёт почасовые отчёты.
5. Создайте запланированную конференцию → уведомление в боте и появление в списке на сайте.

---

## Команды бота

| Команда | Алиас | Действие |
|---------|-------|----------|
| `/статус` | `/status` | ПРО-лицензии и активные групповые ВКС |
| `/конференции` | `/conferences` | Запланированные на 24 часа |
| `/стоп` | `/stop` | Отключить почасовые отчёты |
| `/старт` | `/start` | Включить почасовые отчёты |
| `/помощь` | `/help` | Список команд |

Команды с упоминанием (`/статус@botname`) тоже работают.

### Автоматические действия

| Событие | Когда | Содержимое |
|---------|-------|------------|
| Почасовой отчёт | Каждый час **09:00–20:00 МСК** (`:00`), если не `/стоп` | Как `/статус` |
| Новая запланированная конференция | Появилась в API с расписанием | Владелец, время (МСК), ссылка `/c/{id}`, тема |

Сообщения — **plain text** (без HTML/Markdown), чтобы в клиенте TrueConf не было литералов `<br />`.

### Не-администраторы

- Обычное сообщение — бот **молчит**
- Команда не от админа — *«Команды доступны только администратору сервера»*

### Первый запуск

При первом опросе бот запоминает уже существующие ID конференций и **не** шлёт по ним уведомления. Сброс: остановить бота, удалить `data/bot_state.json`, запустить снова.

---

## Веб-панель

### Интерфейс

- Метрики: ПРО-лицензии, групповые ВКС, всего запущенных
- Переключатель почасовых отчётов (синхронизирован с ботом)
- Вкладки: **24 часа** | **Сейчас** | **Календарь**
- Live-обновление через SSE (Server-Sent Events)
- Адаптивная вёрстка для телефона и десктопа

### Настройки в браузере (⚙)

| Поле | Назначение |
|------|------------|
| Токен API | Значение `WEB_DASHBOARD_TOKEN`, если задано в `.env` |
| Автообновление | SSE-поток; при выключении — только ручное обновление |

Токен хранится в `localStorage` браузера.

---

## REST API

Базовый URL: `http://127.0.0.1:8080` (или ваш хост/порт).

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/api/health` | Проверка живости (без токена) |
| `GET` | `/api/dashboard` | Сводка метрик и настроек |
| `GET` | `/api/sync` | Полный снимок: метрики + все списки конференций |
| `GET` | `/api/events` | SSE-поток live-обновлений (~3 с) |
| `GET` | `/api/conferences/upcoming?hours=24` | Ближайшие 24 часа |
| `GET` | `/api/conferences/running` | Активные сейчас |
| `GET` | `/api/conferences/scheduled` | Все с расписанием |
| `PATCH` | `/api/settings/reports` | `{ "enabled": true }` или `false` |

### Авторизация

Если задан `WEB_DASHBOARD_TOKEN`:

- HTTP-заголовок: `X-Dashboard-Token: ваш_секрет`
- Для SSE: query-параметр `?dashboard_token=ваш_секрет`

Пример (PowerShell):

```powershell
$h = @{ "X-Dashboard-Token" = "mysecret" }
Invoke-RestMethod http://127.0.0.1:8080/api/dashboard -Headers $h
Invoke-RestMethod http://127.0.0.1:8080/api/health
```

---

## Файлы данных

| Файл | Назначение |
|------|------------|
| `data/bot_state.json` | Состояние бота и настройки, общие для бота и веба |
| `data/bot_state.json.lock` | Блокировка при чтении/записи (создаётся автоматически) |
| `data/.bot.lock` | Запрет второго экземпляра бота |

### Поля `bot_state.json`

| Поле | Описание |
|------|----------|
| `hourly_reports_enabled` | Включены ли почасовые отчёты |
| `known_scheduled_conference_ids` | ID конференций, уже известных боту |
| `admin_chat_id` | ID личного чата с администратором |
| `conference_alerts_sent` | Время последнего алерта по ID |
| `state_revision` | Версия состояния (для синхронизации UI) |

Файл `.env` **не коммитьте** в git — в нём секреты.

---

## Тестирование

### Автотесты (без сервера TrueConf)

```powershell
cd D:\TrueConfProject
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Кратко:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
```

Ожидание: **19 passed**.

| Файл | Что проверяет |
|------|----------------|
| `test_commands.py` | Парсинг команд, права админа |
| `test_texts.py` | Формат текстов (без `<br>`) |
| `test_alert_dedup.py` | Защита от дублей сообщений |
| `test_dashboard.py` | Сериализация данных для веба |
| `test_state_sync.py` | Сохранение состояния, `state_revision` |
| `test_api_client.py` | Отдельный HTTP-клиент на event loop |

### Проверка API

```powershell
.\.venv\Scripts\python.exe scripts\check_api.py
```

### Ручная проверка (минимум для сдачи кейса)

1. `run_all.py` — бот и веб запущены  
2. `/статус` — две метрики, ответ ≤ 3 с  
3. Создать **запланированную** конференцию — одно уведомление админу  
4. `/стоп` и `/старт` — отчёты выкл/вкл; то же на сайте  
5. `/помощь`, `/конференции`  
6. Метрики на сайте = метрики в `/статус`  

Полная матрица: **[TEST_PLAN.md](TEST_PLAN.md)**.

---

## Устранение неполадок

### `ModuleNotFoundError: No module named 'trueconf'`

Запущен **не тот Python**. Решение:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_all.py
```

### `TypeError: Unable to evaluate type annotation 'str | None'`

Используется Python **3.9**. Нужен **3.10+** из `.venv`.

### `Another TrueConf admin bot instance is already running`

Уже работает `run.py` или `run_all.py`. Остановите лишние процессы (см. [Остановка](#остановка)).

### `is bound to a different event loop`

Типично при `run_all.py`, если бот и веб делят один `httpx.AsyncClient` между разными event loop.

**В актуальной версии** это исправлено: `TrueConfApi` создаёт клиент **на каждый** event loop. Если ошибка остаётся:

1. Полностью остановите все процессы (`run_all`, `run.py`, `run_web`).
2. Убедитесь, что запускаете из **этой** папки через `.\.venv\Scripts\python.exe run_all.py`.
3. Не смешивайте старые копии проекта.

### Два уведомления о конференции

Обычно **два процесса бота**. Оставьте один `run.py` или один `run_all.py`.

### В чате `<br />` или эмодзи в алертах

Актуальный код шлёт только plain text. Перезапустите единственный бот из этой папки.

### `TRUECONF_API_TOKEN is required`

Проверьте `.env` в корне `D:\TrueConfProject` и перезапустите.

### Веб: 401 Unauthorized

Задан `WEB_DASHBOARD_TOKEN` — введите тот же токен в ⚙ на сайте. Для локальной отладки очистите переменную в `.env`.

### `GET /licenses/pro` возвращает 500

На части стендов ожидаемо. ПРО-лицензии считаются **резервно** по участникам активных групповых ВКС.

### Порт 8080 занят

Смените `WEB_PORT` в `.env` или завершите процесс на порту.

### Веб не синхронизируется с ботом

- Используйте `run_all.py`, или  
- Запустите оба: `run.py` + `run_web.py` и проверьте, что оба читают один `BOT_STATE_FILE`  
- Включите автообновление в ⚙ на сайте  

---

## Структура проекта

```
TrueConfProject/
├── run.py              # Только бот
├── run_web.py          # Только веб
├── run_all.py          # Бот + веб (рекомендуется)
├── start_bot.bat
├── start_web.bat
├── start_web.ps1
├── start_all.bat
├── requirements.txt
├── .env.example
├── data/
│   ├── bot_state.json
│   └── .bot.lock
├── scripts/
│   └── check_api.py
├── tests/
│   ├── test_commands.py
│   ├── test_texts.py
│   ├── test_alert_dedup.py
│   ├── test_dashboard.py
│   ├── test_state_sync.py
│   └── test_api_client.py
├── TEST_PLAN.md
├── IMPLEMENTATION.md
└── bot/
    ├── app.py
    ├── config.py
    ├── container.py
    ├── clients/api.py
    ├── core/commands.py, texts.py
    ├── handlers/commands.py
    ├── services/
    │   ├── monitoring.py
    │   ├── conferences.py
    │   ├── scheduler.py
    │   ├── messenger.py
    │   ├── dashboard.py
    │   ├── sync.py
    │   └── alert_dedup.py
    ├── storage/state.py, state_lock.py, instance_lock.py
    └── web/
        ├── app.py
        └── static/   # index.html, styles.css, app.js
```

---

## Дополнительные документы

| Файл | Содержание |
|------|------------|
| [TEST_PLAN.md](TEST_PLAN.md) | Пошаговые сценарии для жюри |
| [IMPLEMENTATION.md](IMPLEMENTATION.md) | Архитектурные решения |
| [.env.example](.env.example) | Шаблон переменных окружения |

---

## Шпаргалка команд

```powershell
cd D:\TrueConfProject

.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env

.\.venv\Scripts\python.exe scripts\check_api.py
.\.venv\Scripts\python.exe run_all.py
.\.venv\Scripts\python.exe -m pytest tests/ -q
```

**Создано командой SpaceZ** — кейс TrueConf Admin Bot + веб-панель мониторинга.
