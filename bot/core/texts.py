"""Plain-text message templates (parseMode=text, single line breaks)."""

from __future__ import annotations

from typing import Any

from bot.clients.api import conference_join_url, format_owner, format_start_time


def help_message() -> str:
    return "\n".join(
        [
            "Команды бота администратора TrueConf",
            "/статус — текущая загрузка сервера (ПРО-лицензии и групповые ВКС)",
            "/конференции — запланированные конференции на 24 часа",
            "/стоп — отключить почасовые отчёты (09:00–20:00 МСК)",
            "/старт — включить почасовые отчёты",
            "/помощь — этот список команд",
            "Английские алиасы: /status, /conferences, /stop, /start, /help",
        ]
    )


def status_message(pro_used: int, group_active: int, timestamp: str) -> str:
    return "\n".join(
        [
            f"Загрузка сервера ({timestamp} МСК)",
            f"ПРО-лицензий занято: {pro_used}",
            f"Активных групповых ВКС: {group_active}",
        ]
    )


def hourly_report_message(pro_used: int, group_active: int, time_label: str) -> str:
    return "\n".join(
        [
            f"Почасовой отчёт ({time_label} МСК)",
            f"ПРО-лицензий занято: {pro_used}",
            f"Активных групповых ВКС: {group_active}",
        ]
    )


def reports_disabled_message() -> str:
    return "Почасовые отчёты отключены. Используйте /старт для возобновления."


def reports_enabled_message() -> str:
    return "Почасовые отчёты включены (09:00–20:00 МСК, каждый час)."


def access_denied_message() -> str:
    return "Команды доступны только администратору сервера."


def error_message(details: str) -> str:
    return f"Ошибка при выполнении команды: {details}"


def no_upcoming_conferences_message() -> str:
    return "Запланированных конференций на ближайшие 24 часа нет."


def upcoming_conferences_message(conferences: list[dict[str, Any]], web_base: str) -> str:
    lines = ["Запланированные конференции (24 ч):"]
    for idx, conf in enumerate(conferences, start=1):
        topic = conf.get("topic") or conf.get("id")
        lines.extend(
            [
                f"{idx}. {topic}",
                f"   Владелец: {format_owner(conf)}",
                f"   Начало: {format_start_time(conf)}",
                f"   Ссылка: {conference_join_url(conf, web_base)}",
            ]
        )
    return "\n".join(lines)


def new_conference_alert(conf: dict[str, Any], web_base: str) -> str:
    topic = conf.get("topic") or conf.get("id")
    return "\n".join(
        [
            "Новая запланированная конференция",
            f"Владелец: {format_owner(conf)}",
            f"Начало: {format_start_time(conf)}",
            f"Ссылка: {conference_join_url(conf, web_base)}",
            f"Тема: {topic}",
        ]
    )
