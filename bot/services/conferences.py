"""Scheduled conference queries and change detection."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from bot.clients.api import TrueConfApi
from bot.core import texts
from bot.storage.state import BotState

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ConferenceAlert:
    conference_id: str
    text: str


class ConferenceService:
    def __init__(self, api: TrueConfApi, web_base: str) -> None:
        self._api = api
        self._web_base = web_base

    async def build_upcoming_text(self) -> str:
        upcoming = await self._api.list_upcoming_scheduled(hours=24)
        if not upcoming:
            return texts.no_upcoming_conferences_message()
        return texts.upcoming_conferences_message(upcoming, self._web_base)

    async def collect_new_scheduled_alerts(
        self,
        state: BotState,
        state_file: Path | None = None,
        on_state_changed: Callable[[], None] | None = None,
    ) -> list[ConferenceAlert]:
        """Return alerts for new conferences; persist state before sending."""
        if state_file is not None:
            state.merge_from_disk(state_file)

        scheduled = await self._api.list_scheduled_conferences()
        current_ids = {str(c["id"]) for c in scheduled if c.get("id")}

        if not state.known_scheduled_conference_ids and current_ids:
            state.known_scheduled_conference_ids = current_ids
            if on_state_changed:
                on_state_changed()
            logger.info("Conference watch initialized (%s items)", len(current_ids))
            return []

        new_ids = sorted(current_ids - state.known_scheduled_conference_ids)
        if not new_ids:
            return []

        # Mark as seen immediately to prevent duplicate alerts on next poll.
        state.known_scheduled_conference_ids = current_ids
        if on_state_changed:
            on_state_changed()

        alerts: list[ConferenceAlert] = []
        for conf_id in new_ids:
            if state.was_conference_alert_sent(conf_id):
                logger.info("Conference alert already sent for %s, skipping", conf_id)
                continue
            conf = next(
                (c for c in scheduled if str(c.get("id")) == conf_id),
                None,
            )
            if not conf:
                continue
            conf = await self._api.enrich_conference(conf)
            alerts.append(
                ConferenceAlert(
                    conference_id=conf_id,
                    text=texts.new_conference_alert(conf, self._web_base),
                )
            )

        return alerts
