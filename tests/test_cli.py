import json

from shop_monitor.cli import run_monitor


def test_unconfigured_sources_are_reported_without_failing(tmp_path):
    config = {
        "store": {"enabled": False},
        "avito": {"enabled": False},
        "monitoring": {},
        "quality": {},
        "telegram": {},
    }

    assert run_monitor(config, "all", False, str(tmp_path)) == 0

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["sources"] == []
    assert report["freshness"]["store"] == "not_configured"
    assert report["freshness"]["avito_items"] == "not_configured"
    assert len(report["notices"]) == 2

def test_notify_sends_report_even_without_new_recommendations(tmp_path, monkeypatch):
    from shop_monitor import cli

    sent = []
    monkeypatch.setattr(cli, "send_message", lambda token, chat, message: sent.append((token, chat, message)) or {"ok": True})
    config = {
        "store": {"enabled": False},
        "avito": {"enabled": False},
        "monitoring": {},
        "quality": {},
        "telegram": {"bot_token": "test-token", "chat_id": "123456"},
    }

    assert cli.run_monitor(config, "all", True, str(tmp_path)) == 0

    assert len(sent) == 1
    assert sent[0][0:2] == ("test-token", "123456")
    assert "Новых рекомендаций" in sent[0][2]
