from shop_monitor.quality import evaluate_products


def test_quality_rules_flag_missing_fields():
    findings = evaluate_products(
        [{"id": 42, "title": "", "description": "short", "price": 0, "image_count": 0}],
        {"minimum_description_length": 20, "minimum_images": 2, "require_price": True, "require_title": True},
    )
    assert {item["code"] for item in findings} == {
        "missing_title", "short_description", "few_images", "invalid_price"
    }


def test_complete_product_has_no_findings():
    findings = evaluate_products(
        [{"id": 1, "title": "Пенопласт", "description": "x" * 100, "price": "1200", "image_count": 2}],
        {"minimum_description_length": 80, "minimum_images": 2, "require_price": True, "require_title": True},
    )
    assert findings == []


def test_price_with_currency_suffix_is_numeric():
    findings = evaluate_products(
        [{"id": 2, "title": "Цемент", "description": "x" * 100, "price": "650 RUB", "image_count": 2}],
        {"minimum_description_length": 80, "minimum_images": 2, "require_price": True, "require_title": True},
    )
    assert findings == []


def test_price_with_thousands_separator_and_currency_is_numeric():
    findings = evaluate_products(
        [{"id": 3, "title": "Смесь", "description": "x" * 100, "price": "1 250,50 RUB", "image_count": 2}],
        {"minimum_description_length": 80, "minimum_images": 2, "require_price": True, "require_title": True},
    )
    assert findings == []
