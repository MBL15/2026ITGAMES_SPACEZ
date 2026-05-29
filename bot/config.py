"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

MOSCOW_TZ = "Europe/Moscow"
REPORT_HOUR_START = 9
REPORT_HOUR_END = 20


@dataclass(frozen=True)
class Settings:
    server: str
    https: bool
    verify_ssl: bool
    api_token: str
    bot_login: str
    bot_password: str
    admin_login: str
    state_file: Path
    conference_poll_interval: int
    web_host: str
    web_port: int
    dashboard_token: str

    @property
    def api_base(self) -> str:
        scheme = "https" if self.https else "http"
        host = self.server.removeprefix("https://").removeprefix("http://").rstrip("/")
        return f"{scheme}://{host}/api/v4"

    @property
    def web_base(self) -> str:
        scheme = "https" if self.https else "http"
        host = self.server.removeprefix("https://").removeprefix("http://").rstrip("/")
        return f"{scheme}://{host}"


def load_settings() -> Settings:
    server = os.getenv("TRUECONF_SERVER", "").strip()
    if not server:
        raise ValueError("TRUECONF_SERVER is required")

    state_path = Path(os.getenv("BOT_STATE_FILE", "data/bot_state.json"))
    return Settings(
        server=server,
        https=os.getenv("TRUECONF_HTTPS", "true").lower() in ("1", "true", "yes"),
        verify_ssl=os.getenv("TRUECONF_VERIFY_SSL", "false").lower() in ("1", "true", "yes"),
        api_token=os.getenv("TRUECONF_API_TOKEN", "").strip(),
        bot_login=os.getenv("TRUECONF_BOT_LOGIN", "").strip(),
        bot_password=os.getenv("TRUECONF_BOT_PASSWORD", "").strip(),
        admin_login=os.getenv("TRUECONF_ADMIN_LOGIN", "").strip(),
        state_file=state_path,
        conference_poll_interval=int(os.getenv("CONFERENCE_POLL_INTERVAL", "10")),
        web_host=os.getenv("WEB_HOST", "0.0.0.0"),
        web_port=int(os.getenv("WEB_PORT", "8080")),
        dashboard_token=os.getenv("WEB_DASHBOARD_TOKEN", "").strip(),
    )
