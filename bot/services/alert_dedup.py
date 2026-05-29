"""Detect legacy / duplicate conference alert payloads."""

from __future__ import annotations

import re
import time

_LEGACY_ALERT_RE = re.compile(r"🆕|<br\s*/?>|\n•\s", re.IGNORECASE)
_CONFERENCE_ALERT_MARKER = "запланированная конференция"


def is_legacy_conference_alert(text: str) -> bool:
    """Old HTML template (emoji, bullets, <br />). Must never be sent."""
    if _CONFERENCE_ALERT_MARKER not in text.lower():
        return False
    return bool(_LEGACY_ALERT_RE.search(text))


class RecentOutboundDedup:
    """In-process guard against duplicate sends within a short window."""

    def __init__(self, ttl_seconds: float = 120.0) -> None:
        self._ttl = ttl_seconds
        self._fingerprints: dict[str, float] = {}

    def is_duplicate(self, text: str) -> bool:
        now = time.time()
        self._prune(now)
        key = str(hash(text.strip()))
        last = self._fingerprints.get(key)
        if last is not None and (now - last) < self._ttl:
            return True
        self._fingerprints[key] = now
        return False

    def _prune(self, now: float) -> None:
        expired = [k for k, ts in self._fingerprints.items() if (now - ts) >= self._ttl]
        for key in expired:
            del self._fingerprints[key]
