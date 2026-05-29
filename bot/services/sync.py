"""Cross-thread notifications when shared state or live data should refresh the UI."""

from __future__ import annotations

import asyncio
import threading


class SyncNotifier:
    """Wakes SSE subscribers when bot or web persists bot_state.json.

    Uses a thread-safe generation counter (not asyncio.Event) so run_all.py
    can share one container between the bot loop and the uvicorn thread.
    """

    def __init__(self) -> None:
        self._generation = 0
        self._lock = threading.Lock()

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    def notify(self) -> None:
        with self._lock:
            self._generation += 1

    async def wait_for_change(self, after_generation: int, timeout: float) -> bool:
        """Return True if generation changed before timeout."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while True:
            with self._lock:
                if self._generation > after_generation:
                    return True
            remaining = deadline - loop.time()
            if remaining <= 0:
                return False
            await asyncio.sleep(min(0.2, remaining))
