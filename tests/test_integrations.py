from unittest.mock import patch

from shop_monitor.integrations.avito import AvitoClient
from shop_monitor.integrations.shop_rest import ShopRestClient


def test_avito_stats_request_uses_stats_api_v2_contract():
    client = AvitoClient({
        "client_id": "client",
        "client_secret": "secret",
        "user_id": "12345",
        "stats_path": "/stats/v2/accounts/{user_id}/items",
        "stats_request": {
            "grouping": "item",
            "limit": 1000,
            "offset": 0,
            "metrics": ["views", "contacts", "favorites"],
        },
    })
    client._token = "test-token"

    with patch("shop_monitor.integrations.avito.request_json", return_value={"result": {"groupings": []}}) as request:
        client.fetch_statistics(7)

    args, kwargs = request.call_args
    assert args[0] == "POST"
    assert args[1].endswith("/stats/v2/accounts/12345/items")
    body = kwargs["json_body"]
    assert body["grouping"] == "item"
    assert body["limit"] == 1000
    assert body["offset"] == 0
    assert body["metrics"] == ["views", "contacts", "favorites"]
    assert body["dateFrom"]
    assert body["dateTo"]


def test_shop_rest_adapter_maps_fields_from_configured_json():
    client = ShopRestClient({
        "base_url": "https://shop.example",
        "items_path": "/api/catalog",
        "response_key": "payload.products",
        "page_parameter": "page",
        "page_size_parameter": "limit",
        "page_size": 20,
        "max_pages": 2,
        "field_map": {
            "id": "product.id",
            "title": "product.name",
            "description": "content.description",
            "price": "pricing.amount",
            "images": "media.images",
            "url": "url",
        },
    })
    response = {"payload": {"products": [{
        "product": {"id": 7, "name": "Пенофол"},
        "content": {"description": "Описание"},
        "pricing": {"amount": 990},
        "media": {"images": ["one.jpg", "two.jpg"]},
        "url": "https://shop.example/p/7",
    }]}}

    with patch("shop_monitor.integrations.shop_rest.request_json", return_value=response):
        products = client.fetch_products()

    assert len(products) == 1
    assert products[0]["id"] == 7
    assert products[0]["title"] == "Пенофол"
    assert products[0]["image_count"] == 2
