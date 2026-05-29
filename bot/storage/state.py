"""Persistent bot state."""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from bot.storage.state_lock import state_file_lock


@dataclass
class BotState:
    hourly_reports_enabled: bool = True
    known_scheduled_conference_ids: set[str] = field(default_factory=set)
    admin_chat_id: str | None = None
    conference_alerts_sent: dict[str, float] = field(default_factory=dict)
    state_revision: int = 0

    def _to_dict(self) -> dict:
        return {
            "hourly_reports_enabled": self.hourly_reports_enabled,
            "known_scheduled_conference_ids": sorted(self.known_scheduled_conference_ids),
            "admin_chat_id": self.admin_chat_id,
            "conference_alerts_sent": self.conference_alerts_sent,
            "state_revision": self.state_revision,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = path.with_suffix(path.suffix + ".lock")
        with state_file_lock(lock_path):
            next_revision = self.state_revision + 1
            if path.exists():
                try:
                    existing = json.loads(path.read_text(encoding="utf-8"))
                    next_revision = int(existing.get("state_revision", 0)) + 1
                except (json.JSONDecodeError, OSError):
                    pass
            self.state_revision = next_revision
            payload = json.dumps(self._to_dict(), ensure_ascii=False, indent=2)
            fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(payload)
                os.replace(tmp, path)
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise

    @classmethod
    def load(cls, path: Path) -> BotState:
        if not path.exists():
            return cls()
        lock_path = path.with_suffix(path.suffix + ".lock")
        with state_file_lock(lock_path):
            data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> BotState:
        raw_sent = data.get("conference_alerts_sent") or {}
        alerts_sent = {str(k): float(v) for k, v in raw_sent.items()}
        return cls(
            hourly_reports_enabled=bool(data.get("hourly_reports_enabled", True)),
            known_scheduled_conference_ids={
                str(x) for x in data.get("known_scheduled_conference_ids", [])
            },
            admin_chat_id=data.get("admin_chat_id"),
            conference_alerts_sent=alerts_sent,
            state_revision=int(data.get("state_revision", 0)),
        )

    def was_conference_alert_sent(
        self, conference_id: str, ttl_seconds: float = 86400.0
    ) -> bool:
        ts = self.conference_alerts_sent.get(str(conference_id))
        if ts is None:
            return False
        return (time.time() - ts) < ttl_seconds

    def mark_conference_alert_sent(self, conference_id: str) -> None:
        self.conference_alerts_sent[str(conference_id)] = time.time()
        self._prune_conference_alerts(ttl_seconds=86400.0 * 7)

    def _prune_conference_alerts(self, ttl_seconds: float) -> None:
        now = time.time()
        expired = [
            cid
            for cid, ts in self.conference_alerts_sent.items()
            if (now - ts) >= ttl_seconds
        ]
        for cid in expired:
            del self.conference_alerts_sent[cid]

    def merge_from_disk(self, path: Path) -> None:
        """Reload fields shared across bot/web processes."""
        fresh = self.load(path)
        self.hourly_reports_enabled = fresh.hourly_reports_enabled
        self.known_scheduled_conference_ids = fresh.known_scheduled_conference_ids
        self.admin_chat_id = fresh.admin_chat_id or self.admin_chat_id
        self.conference_alerts_sent = fresh.conference_alerts_sent
        self.state_revision = fresh.state_revision
