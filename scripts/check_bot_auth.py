"""Check Chatbot Connector credentials. Run: .venv\\Scripts\\python.exe scripts\\check_bot_auth.py"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.config import load_settings  # noqa: E402
from bot.credentials import CredentialsError, check_bot_password, is_placeholder  # noqa: E402
from bot.paths import python_cmd  # noqa: E402


def main() -> None:
    settings = load_settings()
    print(f"Bot: {settings.bot_login} @ {settings.server}")
    if is_placeholder(settings.bot_password):
        print("FAIL: TRUECONF_BOT_PASSWORD is still a placeholder in .env")
        print(f"Run: {python_cmd('scripts/setup_env.py')}")
        sys.exit(1)
    try:
        check_bot_password(settings)
    except CredentialsError as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
    print("OK: bot login and password accepted by server")


if __name__ == "__main__":
    main()
