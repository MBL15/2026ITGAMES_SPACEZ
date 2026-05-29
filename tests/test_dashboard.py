"""Dashboard serialization tests."""

from bot.services.dashboard import DashboardService


def test_serialize_conference_plain_strings():
    svc = DashboardService.__new__(DashboardService)
    svc._settings = type("S", (), {"web_base": "https://example.com"})()

    conf = {
        "id": "123",
        "topic": "Test",
        "owner": "user@test",
        "state": "stopped",
        "mode": "PxP",
        "schedule_type": "week",
        "schedule": {"start_time": 1780000000},
        "url": "https://example.com/c/123",
    }
    item = svc._serialize_conference(conf)

    assert item["topic"] == "Test"
    assert "br" not in item["topic"].lower()
    assert item["is_group"] is False
    assert item["url"].startswith("https://")
