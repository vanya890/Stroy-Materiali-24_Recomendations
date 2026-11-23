import json

from scripts.export_ai_review_data import export


def test_export_includes_descriptions_and_excludes_private_state(tmp_path):
    state = {
        "generated_at": "2026-11-23T10:00:00+00:00",
        "access_token": "must-not-export",
        "store_products": [{
            "id": "p-1",
            "title": "Цемент",
            "description": "Портландцемент ЦЕМ I 42,5Н",
            "price": "500",
            "url": "https://example.com/p-1",
            "images": ["https://example.com/image.jpg"],
            "image_count": 1,
            "attributes": {"strength": "42.5"},
        }],
        "avito_items": [{
            "id": "a-1",
            "title": "Цемент в мешках",
            "description": "Объявление с подробным описанием",
            "attributes": [{"name": "Фасовка", "value": "50 кг"}],
        }],
        "raw_api_response": {"secret": "do-not-copy"},
    }
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    output = tmp_path / "out"

    payload = export(state_path, None, output)
    exported = (output / "review-input.json").read_text(encoding="utf-8")

    assert payload["store_products"][0]["description"] == "Портландцемент ЦЕМ I 42,5Н"
    assert payload["avito_items"][0]["description"] == "Объявление с подробным описанием"
    assert payload["store_products"][0]["attributes"] == {"strength": "42.5"}
    assert payload["avito_items"][0]["attributes"][0]["value"] == "50 кг"
    assert "must-not-export" not in exported
    assert "do-not-copy" not in exported


def test_export_reports_missing_avito_descriptions(tmp_path):
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps({
        "store_products": [],
        "avito_items": [{"id": "1", "title": "Объявление"}],
    }), encoding="utf-8")
    payload = export(state_path, None, tmp_path / "out")

    assert payload["avito_items"][0]["description"] == ""
    assert payload["counts"] == {"store_products": 0, "avito_items": 1}
