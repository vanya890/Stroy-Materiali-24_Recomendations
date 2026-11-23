import json

from scripts.build_public_site import build


def test_public_dataset_includes_latest_copy_ready_product_review(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "ai-reviews").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "ai-reviews" / "2026-11-23-live-review.json").write_text(
        json.dumps({"generated_at": "2026-11-23T14:00:00Z", "recommendations": []}),
        encoding="utf-8",
    )
    (tmp_path / "ai-reviews" / "2026-11-23-copy-ready-review.json").write_text(
        json.dumps({
            "generated_at": "2026-11-23T18:00:00Z",
            "recommendations": [],
            "product_reviews": [{
                "item_id": "p-42",
                "title": "Клей плиточный",
                "url": "https://shop.example/p-42",
                "severity": "high",
                "audit_summary": "Описание не раскрывает назначение.",
                "strengths": ["Указан тип товара"],
                "issues": ["Нет расхода на упаковке"],
                "factual_gaps": ["Расход не подтверждён"],
                "original_title": "Клей",
                "original_description": "Старый текст",
                "recommended_title": "Клей плиточный",
                "description_markdown": "## Назначение\\n\\n**Клей плиточный**",
                "meta_title": "Клей плиточный купить",
                "meta_description": "Описание клея.",
                "search_terms": ["клей плиточный"],
                "search_aliases": ["tile adhesive"],
                "alternative_titles": ["Клей для плитки"],
                "editorial_notes": "Не добавлять расход без источника.",
                "confidence": "high",
                "private_token": "must-not-leak",
            }],
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    (tmp_path / "data" / "state.json").write_text(
        json.dumps({"store_products": [], "avito_items": []}), encoding="utf-8"
    )
    (tmp_path / "data" / "report.json").write_text("{}", encoding="utf-8")

    payload = build(tmp_path / "data")

    assert payload["ai_review"]["report_file"] == "2026-11-23-copy-ready-review.json"
    assert payload["ai_review"]["content_reviews_count"] == 1
    draft = payload["ai_content_reviews"][0]
    assert draft["description_markdown"].startswith("## Назначение")
    assert draft["search_aliases"] == ["tile adhesive"]
    assert draft["alternative_titles"] == ["Клей для плитки"]
    assert "private_token" not in json.dumps(payload, ensure_ascii=False)
    assert "must-not-leak" not in json.dumps(payload, ensure_ascii=False)
