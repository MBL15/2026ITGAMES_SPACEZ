"""Shared service container for bot and web dashboard."""

from __future__ import annotations

from typing import Any

from bot.clients.api import TrueConfApi
from bot.config import Settings, load_settings
from bot.services.conferences import ConferenceService
from bot.services.dashboard import DashboardService
from bot.services.monitoring import MonitoringService
from bot.services.sync import SyncNotifier
from bot.storage.state import BotState


class ApplicationContainer:
    """Single source of TrueConf data for messenger bot and web UI."""

    SYNC_PUSH_INTERVAL_SEC = 3.0

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.sync = SyncNotifier()
        self.state = BotState.load(self.settings.state_file)
        self.api = TrueConfApi(self.settings)
        self.monitoring = MonitoringService(self.api)
        self.conferences = ConferenceService(self.api, self.settings.web_base)
        self.dashboard = DashboardService(
            api=self.api,
            conferences=self.conferences,
            state=self.state,
            settings=self.settings,
        )

    def reload_state(self) -> None:
        """Read latest bot_state.json (written by bot or web)."""
        self.state.merge_from_disk(self.settings.state_file)

    def persist_state(self) -> None:
        self.state.save(self.settings.state_file)
        self.sync.notify()

    async def build_sync_payload(self) -> dict[str, Any]:
        """One snapshot: metrics, settings, all conference lists (bot + web stay aligned)."""
        self.reload_state()
        return await self.dashboard.build_sync_payload()

    async def close(self) -> None:
        await self.api.aclose()
