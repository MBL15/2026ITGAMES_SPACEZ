"""Application composition root and lifecycle."""

from __future__ import annotations

import asyncio
import logging
import sys

from trueconf import Bot, Dispatcher
from trueconf.exceptions import InvalidGrantError

from bot.config import load_prepared_settings
from bot.container import ApplicationContainer
from bot.credentials import CredentialsError
from bot.paths import python_cmd
from bot.logging_setup import setup_logging
from bot.handlers.commands import create_command_router
from bot.services.messenger import AdminMessenger
from bot.services.scheduler import SchedulerService
from bot.storage.instance_lock import BotInstanceLock, BotInstanceLockError

logger = logging.getLogger(__name__)


class BotApplication:
    def __init__(self, container: ApplicationContainer | None = None) -> None:
        self.container = container or ApplicationContainer()
        self._bot: Bot | None = None
        self._scheduler: SchedulerService | None = None

    async def run(self) -> None:
        settings = self.container.settings
        state = self.container.state

        lock = BotInstanceLock(settings.state_file.parent / ".bot.lock")
        try:
            lock.acquire()
        except BotInstanceLockError as exc:
            logger.error("%s", exc)
            sys.exit(1)

        dp = Dispatcher()
        bot = Bot.from_credentials(
            server=settings.server,
            username=settings.bot_login,
            password=settings.bot_password,
            dispatcher=dp,
            verify_ssl=settings.verify_ssl,
            https=settings.https,
            receive_unread_messages=False,
        )

        messenger = AdminMessenger(bot, settings.admin_login)
        if state.admin_chat_id:
            messenger.bind_admin_chat(state.admin_chat_id)

        dp.include_router(
            create_command_router(
                admin_login=settings.admin_login,
                bot_login=settings.bot_login,
                state=state,
                state_file=settings.state_file,
                messenger=messenger,
                monitoring=self.container.monitoring,
                conferences=self.container.conferences,
                on_state_changed=self.container.persist_state,
            )
        )

        self._bot = bot
        self._scheduler = SchedulerService(
            settings=settings,
            state=state,
            messenger=messenger,
            monitoring=self.container.monitoring,
            conferences=self.container.conferences,
            on_state_changed=self.container.persist_state,
        )
        self._scheduler.start()

        logger.info(
            "Bot started | server=%s | admin=%s | reports=%s",
            settings.server,
            settings.admin_login,
            state.hourly_reports_enabled,
        )

        try:
            await bot.run()
        finally:
            if self._scheduler:
                self._scheduler.stop()
            await self.container.close()

def main() -> None:
    setup_logging()
    try:
        settings = load_prepared_settings(verify_bot=True)
        asyncio.run(BotApplication(ApplicationContainer(settings)).run())
    except KeyboardInterrupt:
        logger.info("Stopped by user")
    except (CredentialsError, ValueError) as exc:
        logger.error("%s", exc)
        sys.exit(1)
    except InvalidGrantError:
        logger.error(
            "Неверный TRUECONF_BOT_LOGIN или TRUECONF_BOT_PASSWORD. "
            f"Запустите: {python_cmd('scripts/setup_env.py')}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
