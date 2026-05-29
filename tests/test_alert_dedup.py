"""Conference alert deduplication and legacy format blocking."""

from pathlib import Path

from bot.services.alert_dedup import is_legacy_conference_alert
from bot.storage.state import BotState


def test_legacy_conference_alert_detected():
    old = (
        "🆕 Новая запланированная конференция <br />"
        "• Владелец: team@test"
    )
    assert is_legacy_conference_alert(old)


def test_new_conference_alert_not_legacy():
    new = "\n".join(
        [
            "Новая запланированная конференция",
            "Владелец: team@test",
            "Начало: 30.05.2026 10:00 (МСК)",
        ]
    )
    assert not is_legacy_conference_alert(new)


def test_state_conference_alert_dedup(tmp_path: Path):
    state_file = tmp_path / "state.json"
    state = BotState()
    state.mark_conference_alert_sent("123")
    state.save(state_file)

    loaded = BotState.load(state_file)
    assert loaded.was_conference_alert_sent("123")
    assert not loaded.was_conference_alert_sent("999")
