"""Cross-process lock for bot_state.json (bot + web)."""

from __future__ import annotations

import contextlib
import sys
import time
from pathlib import Path


@contextlib.contextmanager
def state_file_lock(lock_path: Path, timeout: float = 5.0):
    """Exclusive lock so bot and web do not corrupt shared state."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    handle = None
    while True:
        try:
            handle = open(lock_path, "a+b")
            if sys.platform == "win32":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if handle is not None:
                handle.close()
                handle = None
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Could not acquire state lock: {lock_path}") from None
            time.sleep(0.05)

    try:
        yield
    finally:
        if handle is not None:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            finally:
                handle.close()
