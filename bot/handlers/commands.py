"""Administrator command handler."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

from trueconf import F, Message, Router
from trueconf.enums.message_type import MessageType

from bot.core import commands, texts
from bot.services.conferences import ConferenceService
from bot.services.messenger import AdminMessenger
from bot.services.monitoring import MonitoringService
from bot.storage.state import BotState

logger = logging.getLogger(__name__)


def create_command_router(
    admin_login: str,
    bot_login: str,
    state: BotState,
    state_file: Path,
    messenger: AdminMessenger,
    monitoring: MonitoringService,
    conferences: ConferenceService,
    on_state_changed: Callable[[], None],
) -> Router:
    router = Router()

    @router.message(F.text)
    async def handle_command(message: Message) -> None:
        if message.type != MessageType.PLAIN_MESSAGE or not message.text:
            return

        author_id = message.author.id if message.author else ""

        # Ignore bot's own messages echoed back by the server.
        if commands.is_bot_user(author_id, bot_login):
            return

        cmd = commands.parse_command(message.text)
        if cmd is None:
            return

        if not commands.is_admin_user(author_id, admin_login):
            await messenger.reply(message, texts.access_denied_message())
            return

        if message.chat_id and not messenger.admin_chat_id:
            messenger.bind_admin_chat(message.chat_id)
            state.admin_chat_id = str(message.chat_id)
            on_state_changed()

        try:
            text = await _dispatch(
                cmd,
                state,
                state_file,
                monitoring,
                conferences,
                on_state_changed,
            )
            await messenger.reply(message, text)
        except Exception as exc:
            logger.exception("Command %s failed", cmd.value)
            await messenger.reply(message, texts.error_message(str(exc)))

    return router


async def _dispatch(cmd, state, state_file, monitoring, conferences, on_state_changed):
    if cmd == commands.Command.STATUS:
        return await monitoring.build_status_text()
    if cmd == commands.Command.CONFERENCES:
        return await conferences.build_upcoming_text()
    if cmd == commands.Command.STOP:
        state.merge_from_disk(state_file)
        state.hourly_reports_enabled = False
        on_state_changed()
        return texts.reports_disabled_message()
    if cmd == commands.Command.START:
        state.merge_from_disk(state_file)
        state.hourly_reports_enabled = True
        on_state_changed()
        return texts.reports_enabled_message()
    if cmd == commands.Command.HELP:
        return texts.help_message()
    raise ValueError(f"Unknown command: {cmd}")
