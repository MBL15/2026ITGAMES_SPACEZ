"""Run messenger bot and web dashboard together: python run_all.py"""

import asyncio
import logging
import threading

import uvicorn

from bot.app import BotApplication
from bot.logging_setup import setup_logging
from bot.config import load_prepared_settings
from bot.container import ApplicationContainer
from bot.credentials import CredentialsError

logger = logging.getLogger(__name__)


def _start_web_server(settings) -> None:
    uvicorn.run(
        "bot.web.app:app",
        host=settings.web_host,
        port=settings.web_port,
        reload=False,
        log_level="info",
    )


async def _run_bot(container: ApplicationContainer) -> None:
    await BotApplication(container).run()


def main() -> None:
    setup_logging()
    try:
        settings = load_prepared_settings(verify_bot=True)
    except (CredentialsError, ValueError) as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from exc
    container = ApplicationContainer(settings)

    # Share one container between web and bot (same state in memory)
    import bot.web.app as web_app

    web_app._container = container

    web_thread = threading.Thread(
        target=_start_web_server,
        args=(settings,),
        daemon=True,
        name="web-dashboard",
    )
    web_thread.start()
    logger.info(
        "Web dashboard: http://127.0.0.1:%s  |  Bot: %s",
        settings.web_port,
        settings.server,
    )

    try:
        asyncio.run(_run_bot(container))
    except KeyboardInterrupt:
        logger.info("Stopped by user")


if __name__ == "__main__":
    main()
