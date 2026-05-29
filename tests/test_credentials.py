"""Credential validation helpers."""

from pathlib import Path

import pytest

from bot.config import Settings
from bot.credentials import CredentialsError, is_placeholder, validate_credentials


def _settings(**overrides) -> Settings:
    base = dict(
        server="158.160.166.67",
        https=True,
        verify_ssl=False,
        api_token="real-token",
        oauth_client_id="",
        oauth_client_secret="",
        bot_login="bot@test",
        bot_password="secret",
        admin_login="admin@test",
        state_file=Path("data/bot_state.json"),
        conference_poll_interval=10,
        web_host="0.0.0.0",
        web_port=8080,
        dashboard_token="",
    )
    base.update(overrides)
    return Settings(**base)


def test_placeholder_detection():
    assert is_placeholder("your_bot_password")
    assert is_placeholder("")
    assert not is_placeholder("xK9real")


def test_validate_rejects_example_env():
    with pytest.raises(CredentialsError, match="TRUECONF_BOT_PASSWORD"):
        validate_credentials(_settings(bot_password="your_bot_password"))
