from shop_monitor.recommendations import (
    build_recommendations,
    normalize_avito_stats,
    recommendation_key,
)


def test_normalize_stats_and_detect_low_conversion():
    stats = normalize_avito_stats({"result": {"items": [
        {"itemId": 1001, "metrics": {"views": 100, "contacts": 0, "favorites": 4}}
    ]}})
    assert stats[0]["views"] == 100
    recommendations = build_recommendations([], stats, {
        "minimum_views_for_conversion_alert": 30,
        "low_contact_conversion_percent": 1.0,
    })
    assert recommendations[0]["code"] == "low_contact_conversion"
    assert recommendations[0]["severity"] == "high"


def test_normalize_stats_api_v2_groupings_metrics():
    stats = normalize_avito_stats({"result": {"groupings": [
        {
            "id": 1001,
            "type": "item",
            "metrics": [
                {"slug": "views", "value": 250},
                {"slug": "contacts", "value": 5},
                {"slug": "favorites", "value": 12},
            ],
        }
    ]}})
    assert stats == [{
        "id": "1001",
        "views": 250.0,
        "contacts": 5.0,
        "favorites": 12.0,
        "impressions": None,
        "raw_metrics": {
            "id": 1001,
            "type": "item",
            "metrics": [
                {"slug": "views", "value": 250},
                {"slug": "contacts", "value": 5},
                {"slug": "favorites", "value": 12},
            ],
        },
    }]


def test_normalize_stats_api_v2_nested_item_dimension():
    stats = normalize_avito_stats({"result": {"groupings": [
        {
            "dimensions": {"item": {"id": 1002}},
            "metrics": [{"slug": "views", "value": 50}, {"slug": "contacts", "value": 2}],
        }
    ]}})
    assert stats[0]["id"] == "1002"
    assert stats[0]["views"] == 50
    assert stats[0]["contacts"] == 2


def test_no_conversion_alert_below_minimum_views():
    stats = [{"id": "7", "views": 10, "contacts": 0, "favorites": 0}]
    assert build_recommendations([], stats, {"minimum_views_for_conversion_alert": 30}) == []


def test_recommendation_key_is_stable_per_issue():
    first = {"source": "store", "item_id": "42", "code": "few_images", "message": "2 photos"}
    changed = {**first, "message": "3 photos"}
    assert recommendation_key(first) == recommendation_key(changed)
