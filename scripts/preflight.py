"""Validate .env before start. Run: .venv\\Scripts\\python.exe scripts\\preflight.py"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.config import load_prepared_settings  # noqa: E402
from bot.credentials import CredentialsError  # noqa: E402


def main() -> None:
    try:
        settings = load_prepared_settings(verify_bot=True)
    except (CredentialsError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"OK: credentials valid for {settings.server}")
    print(f"    bot={settings.bot_login} admin={settings.admin_login}")


if __name__ == "__main__":
    main()
