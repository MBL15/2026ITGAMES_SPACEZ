"""Quick REST API check (run: py -3.12 scripts/check_api.py)."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.clients.api import TrueConfApi  # noqa: E402
from bot.config import load_prepared_settings  # noqa: E402
from bot.credentials import CredentialsError  # noqa: E402


async def main() -> None:
    try:
        settings = load_prepared_settings(verify_bot=False)
    except (CredentialsError, ValueError) as exc:
        print(f"FAIL: {exc}")
        sys.exit(1)
    api = TrueConfApi(settings)
    try:
        pro, group = await api.get_server_load()
        print(f"PRO licenses in use: {pro}")
        print(f"Active group conferences: {group}")
    finally:
        await api.aclose()


if __name__ == "__main__":
    asyncio.run(main())
