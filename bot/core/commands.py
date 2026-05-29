"""Admin chat command parsing."""

from __future__ import annotations

from enum import Enum


class Command(str, Enum):
    STATUS = "status"
    CONFERENCES = "conferences"
    STOP = "stop"
    START = "start"
    HELP = "help"


_ALIASES: dict[str, Command] = {
    "/статус": Command.STATUS,
    "/status": Command.STATUS,
    "/конференции": Command.CONFERENCES,
    "/conferences": Command.CONFERENCES,
    "/стоп": Command.STOP,
    "/stop": Command.STOP,
    "/старт": Command.START,
    "/start": Command.START,
    "/помощь": Command.HELP,
    "/help": Command.HELP,
}


def parse_command(text: str | None) -> Command | None:
    if not text:
        return None
    token = text.strip().split()[0].lower()
    if "@" in token:
        token = token.split("@", 1)[0]
    return _ALIASES.get(token)


def _login_key(login: str) -> str:
    return login.lower().split("@")[0]


def is_same_user(author_id: str, login: str) -> bool:
    author = author_id.lower()
    target = login.lower()
    return author == target or _login_key(author_id) == _login_key(login)


def is_admin_user(author_id: str, admin_login: str) -> bool:
    return is_same_user(author_id, admin_login)


def is_bot_user(author_id: str, bot_login: str) -> bool:
    return is_same_user(author_id, bot_login)
