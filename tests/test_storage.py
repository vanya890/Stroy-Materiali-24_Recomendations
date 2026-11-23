import json

from shop_monitor.storage import load_state, save_state


def test_load_state_returns_previous_snapshot(tmp_path):
    expected = {"store_products": [{"id": "42"}], "active_recommendation_keys": ["store|42|few_images"]}
    save_state(tmp_path, expected)
    assert load_state(tmp_path) == expected


def test_load_state_handles_missing_or_invalid_json(tmp_path):
    assert load_state(tmp_path) == {}
    (tmp_path / "state.json").write_text("not json", encoding="utf-8")
    assert load_state(tmp_path) == {}
