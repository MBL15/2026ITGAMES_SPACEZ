"""Server load metrics and formatted reports."""

from __future__ import annotations

from datetime import datetime

import pytz

from bot.clients.api import TrueConfApi
from bot.config import MOSCOW_TZ
from bot.core import texts


class MonitoringService:
    def __init__(self, api: TrueConfApi) -> None:
        self._api = api
        self._tz = pytz.timezone(MOSCOW_TZ)

    def _now_label(self, with_date: bool = True) -> str:
        fmt = "%d.%m.%Y %H:%M:%S" if with_date else "%H:%M"
        return datetime.now(self._tz).strftime(fmt)

    async def build_status_text(self) -> str:
        pro, group = await self._api.get_server_load()
        return texts.status_message(pro, group, self._now_label())

    async def build_hourly_report_text(self) -> str:
        pro, group = await self._api.get_server_load()
        return texts.hourly_report_message(pro, group, self._now_label(with_date=False))
