"""Outgoing messages to the administrator (single formatting policy)."""

from __future__ import annotations

import logging
import re

from trueconf import Bot, Message, ParseMode

from bot.services.alert_dedup import RecentOutboundDedup, is_legacy_conference_alert

# TrueConf may render blank lines as visible "<br />" — use single newlines only.
OUTGOING_PARSE_MODE = ParseMode.TEXT

_BR_TAG_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_MULTI_NL_RE = re.compile(r"\n{2,}")

logger = logging.getLogger(__name__)
_recent_outbound = RecentOutboundDedup()


def normalize_plain_text(text: str) -> str:
    """Plain text for TrueConf: no HTML, no double line breaks."""
    cleaned = _BR_TAG_RE.sub("\n", text)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _MULTI_NL_RE.sub("\n", cleaned)
    return cleaned.strip()


class AdminMessenger:
    def __init__(self, bot: Bot, admin_login: str) -> None:
        self._bot = bot
        self._admin_login = admin_login
        self._admin_chat_id: str | None = None

    def bind_admin_chat(self, chat_id: str) -> None:
        self._admin_chat_id = chat_id

    @property
    def admin_chat_id(self) -> str | None:
        return self._admin_chat_id

    async def _resolve_chat_id(self) -> str:
        if self._admin_chat_id:
            return self._admin_chat_id
        response = await self._bot.create_personal_chat(self._admin_login)
        self._admin_chat_id = response.chat_id
        return self._admin_chat_id

    async def send(self, text: str) -> None:
        if is_legacy_conference_alert(text):
            logger.warning("Blocked legacy conference alert format (not sent)")
            return
        body = normalize_plain_text(text)
        if _recent_outbound.is_duplicate(body):
            logger.info("Blocked duplicate outbound message within dedup window")
            return
        chat_id = await self._resolve_chat_id()
        await self._bot.send_message(chat_id, body, parse_mode=OUTGOING_PARSE_MODE)

    async def reply(self, message: Message, text: str) -> None:
        body = normalize_plain_text(text)
        await message.answer(body, parse_mode=OUTGOING_PARSE_MODE)
