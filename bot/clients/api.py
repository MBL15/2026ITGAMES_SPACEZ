"""TrueConf Server REST API v4 client."""

from __future__ import annotations

import asyncio
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
import pytz

from bot.config import Settings

logger = logging.getLogger(__name__)

P2P_MODE = "PxP"
MOSCOW = pytz.timezone("Europe/Moscow")


class TrueConfApiError(Exception):
    """Raised when the TrueConf API returns an error response."""


class TrueConfApi:
    """HTTP client with one AsyncClient per asyncio event loop (run_all: bot + uvicorn)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._web_base = settings.web_base
        self._clients: dict[int, tuple[asyncio.AbstractEventLoop, httpx.AsyncClient]] = {}
        self._clients_lock = threading.Lock()

    def _get_client(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        key = id(loop)
        with self._clients_lock:
            entry = self._clients.get(key)
            if entry is not None:
                return entry[1]
            client = httpx.AsyncClient(
                base_url=self._settings.api_base,
                headers={
                    "Authorization": f"Bearer {self._settings.api_token}",
                    "Accept": "application/json",
                },
                verify=self._settings.verify_ssl,
                timeout=httpx.Timeout(10.0),
            )
            self._clients[key] = (loop, client)
            return client

    async def aclose(self) -> None:
        with self._clients_lock:
            entries = list(self._clients.values())
            self._clients.clear()
        for loop, client in entries:
            try:
                if loop.is_running():
                    future = asyncio.run_coroutine_threadsafe(client.aclose(), loop)
                    future.result(timeout=10)
                else:
                    await client.aclose()
            except Exception:
                logger.warning("Failed to close httpx client for loop %s", loop, exc_info=True)

    async def _get(self, path: str, **params: Any) -> Any:
        client = self._get_client()
        response = await client.get(path, params=params or None)
        if response.status_code >= 400:
            raise TrueConfApiError(
                f"GET {path} failed: {response.status_code} {response.text[:300]}"
            )
        return response.json()

    async def list_conferences(self, **params: Any) -> list[dict[str, Any]]:
        data = await self._get("/conferences", **params)
        return list(data.get("conferences", []))

    async def get_conference(self, conference_id: str) -> dict[str, Any]:
        data = await self._get(f"/conferences/{conference_id}")
        return data.get("conference", data)

    async def list_participants(self, conference_id: str) -> list[dict[str, Any]]:
        data = await self._get(f"/conferences/{conference_id}/participants")
        return list(data.get("list", []))

    async def get_server_load(self) -> tuple[int, int]:
        """Return (pro_licenses_in_use, active_group_conferences)."""
        pro = await self.count_pro_licenses_in_use()
        group = await self.count_active_group_conferences()
        return pro, group

    async def count_active_group_conferences(self) -> int:
        running = await self.list_conferences(state="running")
        return sum(1 for c in running if c.get("mode") != P2P_MODE)

    async def count_pro_licenses_in_use(self) -> int:
        try:
            data = await self._get("/licenses/pro")
            if isinstance(data, dict):
                for key in ("in_use", "used", "count"):
                    if key in data:
                        return int(data[key])
                users = data.get("users") or data.get("list")
                if isinstance(users, list):
                    return len(users)
        except TrueConfApiError:
            pass
        return await self._count_pro_from_group_participants()

    async def _count_pro_from_group_participants(self) -> int:
        running = await self.list_conferences(state="running")
        active_users: set[str] = set()
        for conf in running:
            if conf.get("mode") == P2P_MODE:
                continue
            conf_id = conf.get("id")
            if not conf_id:
                continue
            try:
                participants = await self.list_participants(conf_id)
            except TrueConfApiError:
                continue
            for p in participants:
                if not p.get("leave_time") and p.get("id"):
                    active_users.add(p["id"])
        return len(active_users)

    @staticmethod
    def is_scheduled(conference: dict[str, Any]) -> bool:
        schedule_type = conference.get("schedule_type")
        if schedule_type and schedule_type != "none":
            return True
        schedule = conference.get("schedule") or {}
        return schedule.get("type") not in (None, "none")

    async def list_scheduled_conferences(self) -> list[dict[str, Any]]:
        conferences = await self.list_conferences(page_size=200)
        return [c for c in conferences if self.is_scheduled(c)]

    async def list_upcoming_scheduled(self, hours: int = 24) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        horizon = now + timedelta(hours=hours)
        result: list[dict[str, Any]] = []

        for item in await self.list_scheduled_conferences():
            conf = await self.enrich_conference(item)
            start = extract_schedule_start(conf)
            if start is None or now <= start <= horizon:
                result.append(conf)

        result.sort(
            key=lambda c: extract_schedule_start(c)
            or datetime.max.replace(tzinfo=timezone.utc)
        )
        return result

    async def enrich_conference(self, conference: dict[str, Any]) -> dict[str, Any]:
        if conference.get("url"):
            return conference
        conf_id = conference.get("id")
        if not conf_id:
            return conference
        try:
            return await self.get_conference(conf_id)
        except TrueConfApiError:
            return conference


def extract_schedule_start(conference: dict[str, Any]) -> datetime | None:
    schedule = conference.get("schedule") or {}
    for key in ("start_time", "start_at", "start"):
        raw = schedule.get(key)
        if raw is None:
            continue
        if isinstance(raw, (int, float)):
            return datetime.fromtimestamp(raw, tz=timezone.utc)
        if isinstance(raw, str):
            try:
                return datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                continue
    return None


def format_owner(conference: dict[str, Any]) -> str:
    owner = conference.get("owner") or "—"
    owner_local = owner.split("@")[0] if "@" in owner else owner
    for inv in conference.get("invitations") or []:
        inv_id = inv.get("id") or ""
        if inv_id == owner_local or inv_id in owner:
            name = inv.get("display_name")
            if name:
                return f"{name} ({owner})"
    return owner


def format_start_time(conference: dict[str, Any]) -> str:
    start = extract_schedule_start(conference)
    if start is None:
        schedule = conference.get("schedule") or {}
        return str(schedule.get("type", "не указано"))
    return start.astimezone(MOSCOW).strftime("%d.%m.%Y %H:%M (МСК)")


def conference_join_url(conference: dict[str, Any], web_base: str) -> str:
    url = conference.get("url") or conference.get("web_client_url")
    if url:
        return url
    conf_id = conference.get("id")
    if conf_id:
        return f"{web_base.rstrip('/')}/c/{conf_id}"
    return "—"
