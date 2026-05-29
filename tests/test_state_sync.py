"""Shared state and sync notifier tests."""

import asyncio

from bot.services.sync import SyncNotifier
from bot.storage.state import BotState


def test_state_revision_increments_on_save(tmp_path):
    path = tmp_path / "bot_state.json"
    state = BotState(hourly_reports_enabled=True)
    state.save(path)
    assert state.state_revision == 1

    state.hourly_reports_enabled = False
    state.save(path)
    assert state.state_revision == 2

    loaded = BotState.load(path)
    assert loaded.state_revision == 2
    assert loaded.hourly_reports_enabled is False


def test_merge_from_disk_picks_web_changes(tmp_path):
    path = tmp_path / "bot_state.json"
    bot = BotState(hourly_reports_enabled=True)
    bot.save(path)

    web = BotState.load(path)
    web.hourly_reports_enabled = False
    web.save(path)

    bot.merge_from_disk(path)
    assert bot.hourly_reports_enabled is False
    assert bot.state_revision == 2


def test_sync_notifier_wakeup():
    async def _run():
        notifier = SyncNotifier()
        notifier.notify()
        return await notifier.wait_for_change(0, timeout=0.1)

    assert asyncio.run(_run()) is True


def test_sync_notifier_across_event_loops():
    """run_all.py: container created before asyncio.run(), bot/web use different loops."""
    notifier = SyncNotifier()

    async def bot_side():
        notifier.notify()
        return notifier.generation

    async def web_side():
        return await notifier.wait_for_change(0, timeout=1.0)

    gen = asyncio.run(bot_side())
    assert gen == 1
    assert asyncio.run(web_side()) is True
