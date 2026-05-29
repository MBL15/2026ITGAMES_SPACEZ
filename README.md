# TrueConf Admin Bot + Web (IT Games 2026, SpaceZ)

Бот в мессенджере TrueConf Server и веб-панель с общими метриками: ПРО-лицензии, групповые ВКС, оповещения о конференциях, команды администратору.

| Стек | |
|------|--|
| Бот | [Chatbot Connector](https://trueconf.com/docs/chatbot-connector/) (`python-trueconf-bot`) |
| Данные | TrueConf Server REST API v4 |
| Веб | FastAPI + SSE |
| Python | **3.10+** (рекомендуется 3.12) |

---

## Быстрый старт

Скопируйте репозиторий в **любую папку** — жёстких путей нет, все скрипты стартуют от своего каталога.

### Windows (CMD)

```bat
install.bat
notepad .env
start_all.bat
```

### Windows (PowerShell)

```powershell
.\install.ps1
.\.venv\Scripts\python.exe scripts\setup_env.py
.\start_all.ps1
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# заполните .env
.venv/bin/python scripts/setup_env.py   # при необходимости
.venv/bin/python run_all.py
```

Панель: **http://127.0.0.1:8080** (порт — `WEB_PORT` в `.env`).

---

## Настройка `.env`

| Переменная | Назначение |
|------------|------------|
| `TRUECONF_SERVER` | IP или хост **без** `https://` |
| `TRUECONF_API_TOKEN` | Bearer для REST API |
| `TRUECONF_BOT_LOGIN` / `TRUECONF_BOT_PASSWORD` | Учётка бота (Chatbot Connector) |
| `TRUECONF_ADMIN_LOGIN` | Кто пишет команды боту |
| `TRUECONF_VERIFY_SSL` | `false` на тестовом стенде с самоподписанным сертификатом |

Вместо `TRUECONF_API_TOKEN` можно указать `TRUECONF_OAUTH_CLIENT_ID` + `TRUECONF_OAUTH_CLIENT_SECRET` — токен REST подставится автоматически.

Проверка:

```bash
# из корня проекта, через venv:
python scripts/preflight.py
python scripts/check_bot_auth.py
python scripts/check_api.py
```

На Windows вместо `python` используйте `.venv\Scripts\python.exe` (или `start_all.bat`).

---

## Запуск

| Режим | Windows | Универсально |
|-------|---------|--------------|
| Бот + веб | `start_all.bat` / `start_all.ps1` | `python run_all.py` |
| Только бот | `start_bot.bat` | `python run.py` |
| Только веб | `start_web.bat` | `python run_web.py` |

Один экземпляр бота на машину (файл `data/.bot.lock`).

---

## Команды бота

От пользователя `TRUECONF_ADMIN_LOGIN`: `/помощь`, `/статус`, `/конференции`, `/стоп`, `/старт` (и англ. алиасы).

---

## Тесты

```bash
python -m pytest tests/ -q
```

Подробный чек-лист: [TEST_PLAN.md](TEST_PLAN.md). Архитектура: [IMPLEMENTATION.md](IMPLEMENTATION.md).

---

## Типичные ошибки

| Симптом | Решение |
|---------|---------|
| `401 Unauthorized` | В `.env` не заглушки — реальный пароль бота и API-токен; `scripts/setup_env.py` |
| `No module named 'trueconf'` | Запуск через venv: `install.bat` или `.venv\Scripts\python.exe` |
| Бот не отвечает | У учётки бота включён Chatbot Connector; только один процесс бота |

---

## Структура

```
bot/          — логика бота, API-клиент, веб
scripts/      — setup_env, preflight, check_*
run_all.py    — бот + веб в одном процессе
data/         — состояние (в git не коммитится)
```
