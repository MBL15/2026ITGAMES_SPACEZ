"""Structured dashboard data for the web UI (same sources as the bot)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytz

from bot.clients.api import (
    P2P_MODE,
    TrueConfApi,
    conference_join_url,
    extract_schedule_start,
    format_owner,
    format_start_time,
)
from bot.config import MOSCOW_TZ, REPORT_HOUR_END, REPORT_HOUR_START, Settings
from bot.services.conferences import ConferenceService
from bot.storage.state import BotState


class DashboardService:
    def __init__(
        self,
        api: TrueConfApi,
        conferences: ConferenceService,
        state: BotState,
        settings: Settings,
    ) -> None:
        self._api = api
        self._conferences = conferences
        self._state = state
        self._settings = settings
        self._tz = pytz.timezone(MOSCOW_TZ)

    def _now_iso(self) -> str:
        return datetime.now(self._tz).isoformat()

    def _reload_state(self) -> None:
        """Sync in-memory state with disk (web + bot may run in separate processes)."""
        self._state.merge_from_disk(self._settings.state_file)

    async def get_summary(self) -> dict[str, Any]:
        self._reload_state()
        return await self._build_summary()

    async def _build_summary(self) -> dict[str, Any]:
        pro, group = await self._api.get_server_load()
        running = await self._api.list_conferences(state="running")
        return {
            "server": self._settings.server,
            "web_base": self._settings.web_base,
            "admin_login": self._settings.admin_login,
            "pro_licenses_in_use": pro,
            "group_conferences_active": group,
            "running_conferences_total": len(running),
            "hourly_reports_enabled": self._state.hourly_reports_enabled,
            "report_window": f"{REPORT_HOUR_START:02d}:00–{REPORT_HOUR_END:02d}:00 МСК",
            "updated_at": self._now_iso(),
            "state_revision": self._state.state_revision,
        }

    async def build_sync_payload(self) -> dict[str, Any]:
        """Single API round-trip set for bot/web parity and live SSE pushes."""
        summary = await self._build_summary()
        upcoming = await self.get_upcoming_conferences(hours=24)
        running = await self.get_running_conferences()
        scheduled = await self.get_scheduled_conferences()
        return {
            "state_revision": self._state.state_revision,
            "summary": summary,
            "conferences": {
                "upcoming": {"items": upcoming, "count": len(upcoming), "hours": 24},
                "running": {"items": running, "count": len(running)},
                "scheduled": {"items": scheduled, "count": len(scheduled)},
            },
        }

    async def get_running_conferences(self) -> list[dict[str, Any]]:
        running = await self._api.list_conferences(state="running")
        return [self._serialize_conference(c) for c in running]

    async def get_upcoming_conferences(self, hours: int = 24) -> list[dict[str, Any]]:
        upcoming = await self._api.list_upcoming_scheduled(hours=hours)
        return [self._serialize_conference(c) for c in upcoming]

    async def get_scheduled_conferences(self) -> list[dict[str, Any]]:
        scheduled = await self._api.list_scheduled_conferences()
        items = [await self._api.enrich_conference(c) for c in scheduled]
        return [self._serialize_conference(c) for c in items]

    def set_hourly_reports(self, enabled: bool) -> None:
        self._state.hourly_reports_enabled = enabled

    def _serialize_conference(self, conf: dict[str, Any]) -> dict[str, Any]:
        start_dt = extract_schedule_start(conf)
        return {
            "id": conf.get("id"),
            "topic": conf.get("topic") or conf.get("id"),
            "owner": format_owner(conf),
            "state": conf.get("state"),
            "mode": conf.get("mode"),
            "is_group": conf.get("mode") != P2P_MODE,
            "schedule_type": conf.get("schedule_type") or (conf.get("schedule") or {}).get("type"),
            "start_time": format_start_time(conf),
            "start_time_iso": start_dt.isoformat() if start_dt else None,
            "url": conference_join_url(conf, self._settings.web_base),
        }
