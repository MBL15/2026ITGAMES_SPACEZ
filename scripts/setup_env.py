"""Interactive .env setup — run: .venv\\Scripts\\python.exe scripts\\setup_env.py"""

from __future__ import annotations

import getpass
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"
EXAMPLE_PATH = ROOT / ".env.example"


def _read_env() -> dict[str, str]:
    if not ENV_PATH.exists():
        if EXAMPLE_PATH.exists():
            ENV_PATH.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            print("ERROR: .env.example not found", file=sys.stderr)
            sys.exit(1)
    values: dict[str, str] = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if "=" in line:
            key, _, val = line.partition("=")
            values[key.strip()] = val.strip()
    return values


def _write_env(values: dict[str, str]) -> None:
    lines: list[str] = []
    seen: set[str] = set()
    if ENV_PATH.exists():
        raw_lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    else:
        raw_lines = EXAMPLE_PATH.read_text(encoding="utf-8").splitlines()
    for line in raw_lines:
        if not line.strip() or line.strip().startswith("#") or "=" not in line:
            lines.append(line)
            continue
        key, _, _ = line.partition("=")
        key = key.strip()
        seen.add(key)
        if key in values:
            lines.append(f"{key}={values[key]}")
        else:
            lines.append(line)
    for key, val in values.items():
        if key not in seen and val:
            lines.append(f"{key}={val}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _prompt(label: str, current: str, *, secret: bool = False) -> str:
    hint = f" [{current}]" if current and not current.startswith("your_") else ""
    if secret:
        entered = getpass.getpass(f"{label}{hint}: ")
    else:
        entered = input(f"{label}{hint}: ").strip()
    return entered.strip() or current


def main() -> None:
    print("=== TrueConf .env setup ===\n")
    values = _read_env()

    values["TRUECONF_BOT_PASSWORD"] = _prompt(
        "Bot password (TRUECONF_BOT_PASSWORD)",
        values.get("TRUECONF_BOT_PASSWORD", ""),
        secret=True,
    )
    values["TRUECONF_API_TOKEN"] = _prompt(
        "REST API token (TRUECONF_API_TOKEN, Enter to skip if using OAuth)",
        values.get("TRUECONF_API_TOKEN", ""),
        secret=True,
    )
    if not values.get("TRUECONF_API_TOKEN") or values["TRUECONF_API_TOKEN"].startswith("your_"):
        values["TRUECONF_OAUTH_CLIENT_ID"] = _prompt(
            "OAuth Application ID (TRUECONF_OAUTH_CLIENT_ID)",
            values.get("TRUECONF_OAUTH_CLIENT_ID", ""),
        )
        values["TRUECONF_OAUTH_CLIENT_SECRET"] = _prompt(
            "OAuth Secret (TRUECONF_OAUTH_CLIENT_SECRET)",
            values.get("TRUECONF_OAUTH_CLIENT_SECRET", ""),
            secret=True,
        )

    _write_env(values)
    print(f"\nSaved: {ENV_PATH}")
    print("\nVerify:")
    print(r"  .venv\Scripts\python.exe scripts\check_bot_auth.py")
    print(r"  .venv\Scripts\python.exe scripts\check_api.py")


if __name__ == "__main__":
    main()
