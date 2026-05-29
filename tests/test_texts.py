"""Message text must stay plain (no HTML/Markdown tags)."""

import re

from bot.core import texts
from bot.services.messenger import normalize_plain_text

BR_PATTERN = re.compile(r"<br\s*/?>", re.IGNORECASE)
EMOJI_PATTERN = re.compile(
    "[\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF]", re.UNICODE
)


def assert_plain(text: str) -> None:
    assert not BR_PATTERN.search(text), f"contains <br> tag: {text!r}"
    assert not EMOJI_PATTERN.search(text), f"contains emoji: {text!r}"


def test_help_message_plain():
    assert_plain(texts.help_message())


def test_status_message_plain():
    assert_plain(texts.status_message(3, 2, "29.05.2026 12:00:00"))


def test_new_conference_alert_plain():
    conf = {
        "id": "123",
        "owner": "user@test",
        "topic": "Тест",
        "url": "https://server/c/123",
        "schedule": {"start_time": 1780000000},
    }
    assert_plain(texts.new_conference_alert(conf, "https://server"))


def test_messenger_normalizes_br_and_double_newlines():
    raw = "line1<br />line2\n\nline3"
    assert normalize_plain_text(raw) == "line1\nline2\nline3"
