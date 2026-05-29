"""Command parsing tests."""

from bot.core.commands import Command, is_admin_user, is_bot_user, parse_command


def test_parse_russian_commands():
    assert parse_command("/статус") == Command.STATUS
    assert parse_command("/конференции") == Command.CONFERENCES
    assert parse_command("/стоп") == Command.STOP
    assert parse_command("/старт") == Command.START
    assert parse_command("/помощь") == Command.HELP


def test_parse_english_aliases():
    assert parse_command("/status") == Command.STATUS
    assert parse_command("/help") == Command.HELP


def test_parse_ignores_bot_suffix():
    assert parse_command("/статус@somebot") == Command.STATUS


def test_parse_unknown_returns_none():
    assert parse_command("привет") is None
    assert parse_command("/unknown") is None


def test_is_admin_user():
    assert is_admin_user("team2@it.2026.games", "team2@it.2026.games")
    assert not is_admin_user("other@it.2026.games", "team2@it.2026.games")


def test_is_bot_user():
    assert is_bot_user("bot2@it.2026.games", "bot2@it.2026.games")
    assert not is_bot_user("team2@it.2026.games", "bot2@it.2026.games")
