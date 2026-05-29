"""Prevent multiple bot processes from polling and sending duplicate alerts."""

from __future__ import annotations

import atexit
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl  # type: ignore[import-untyped]


class BotInstanceLockError(RuntimeError):
    pass


class BotInstanceLock:
    def __init__(self, lock_path: Path) -> None:
        self._lock_path = lock_path
        self._file = None

    def acquire(self) -> None:
        self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self._lock_path, "a+b")
        try:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            handle.close()
            raise BotInstanceLockError(
                "Another TrueConf admin bot instance is already running. "
                "Stop the old process (run.py / run_all.py) and start only one copy."
            ) from exc

        handle.seek(0)
        handle.truncate()
        handle.write(str(os.getpid()).encode())
        handle.flush()
        self._file = handle
        atexit.register(self.release)

    def release(self) -> None:
        if not self._file:
            return
        try:
            if sys.platform == "win32":
                self._file.seek(0)
                msvcrt.locking(self._file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(self._file.fileno(), fcntl.LOCK_UN)
            self._file.close()
        finally:
            self._file = None
            try:
                self._lock_path.unlink(missing_ok=True)
            except OSError:
                pass
