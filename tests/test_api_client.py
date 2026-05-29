"""TrueConf API client loop isolation tests."""

import asyncio
from pathlib import Path

import pytest

from bot.clients.api import TrueConfApi
from bot.config import Settings


@pytest.fixture
def api():
    settings = Settings(
        server="test.example.com",
        https=True,
        verify_ssl=False,
        api_token="token",
        oauth_client_id="",
        oauth_client_secret="",
        bot_login="bot@test",
        bot_password="secret",
        admin_login="admin@test",
        state_file=Path("data/bot_state.json"),
        conference_poll_interval=10,
        web_host="127.0.0.1",
        web_port=8080,
        dashboard_token="",
    )
    client = TrueConfApi(settings)
    yield client
    asyncio.run(client.aclose())


def test_separate_httpx_client_per_event_loop(api: TrueConfApi):
    async def get_client_id():
        return id(api._get_client())

    first = asyncio.run(get_client_id())
    second = asyncio.run(get_client_id())
    assert first != second

    async def both():
        a = id(api._get_client())
        b = id(api._get_client())
        assert a == b
        return a

    third = asyncio.run(both())
    assert third != first
