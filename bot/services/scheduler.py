"""Background jobs: hourly reports and conference polling."""

from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from bot.config import REPORT_HOUR_END, REPORT_HOUR_START, Settings
from bot.services.conferences import ConferenceService
from bot.services.messenger import AdminMessenger
from bot.services.monitoring import MonitoringService
from bot.storage.state import BotState

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(
        self,
        settings: Settings,
        state: BotState,
        messenger: AdminMessenger,
        monitoring: MonitoringService,
        conferences: ConferenceService,
        on_state_changed,
    ) -> None:
        self._settings = settings
        self._state = state
        self._messenger = messenger
        self._monitoring = monitoring
        self._conferences = conferences
        self._on_state_changed = on_state_changed
        self._scheduler = AsyncIOScheduler(timezone="Europe/Moscow")

    def start(self) -> None:
        self._scheduler.add_job(
            self._hourly_report,
            CronTrigger(
                minute=0,
                hour=f"{REPORT_HOUR_START}-{REPORT_HOUR_END}",
                timezone="Europe/Moscow",
            ),
            id="hourly_report",
            replace_existing=True,
            max_instances=1,
        )
        self._scheduler.add_job(
            self._poll_conferences,
            "interval",
            seconds=self._settings.conference_poll_interval,
            id="conference_poll",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.start()

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)

    async def _hourly_report(self) -> None:
        fresh = BotState.load(self._settings.state_file)
        if not fresh.hourly_reports_enabled:
            return
        self._state.hourly_reports_enabled = fresh.hourly_reports_enabled
        try:
            text = await self._monitoring.build_hourly_report_text()
            await self._messenger.send(text)
            logger.info("Hourly report sent")
        except Exception:
            logger.exception("Hourly report failed")

    async def _poll_conferences(self) -> None:
        try:
            alerts = await self._conferences.collect_new_scheduled_alerts(
                self._state,
                state_file=self._settings.state_file,
                on_state_changed=self._on_state_changed,
            )
            for alert in alerts:
                self._state.merge_from_disk(self._settings.state_file)
                if self._state.was_conference_alert_sent(alert.conference_id):
                    logger.info(
                        "Conference alert already sent for %s (disk), skipping",
                        alert.conference_id,
                    )
                    continue
                await self._messenger.send(alert.text)
                self._state.mark_conference_alert_sent(alert.conference_id)
                self._on_state_changed()
                logger.info("Conference alert sent for %s", alert.conference_id)
        except Exception:
            logger.exception("Conference poll failed")
