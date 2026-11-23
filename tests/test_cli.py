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
