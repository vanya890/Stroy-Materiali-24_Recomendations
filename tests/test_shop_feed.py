from io import BytesIO
from unittest.mock import patch

import pytest

from shop_monitor.http import ApiError
from shop_monitor.integrations.shop_feed import ShopFeedClient


class FakeResponse(BytesIO):
    headers = {"Content-Type": "application/xml; charset=utf-8"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def test_insales_yml_feed_maps_offer_fields_and_multiple_pictures():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <yml_catalog date="2026-11-23 10:00">
      <shop><name>Store</name><offers>
        <offer id="123" available="true">
          <url>https://stroy-materiali-24.ru/product/example</url>
          <price>650</price><currencyId>RUB</currencyId>
          <categoryId>15</categoryId>
          <picture>https://cdn.example/one.jpg</picture>
          <picture>https://cdn.example/two.jpg</picture>
          <name>Штукатурно-клеевая смесь</name>
          <vendorCode>SKU-123</vendorCode>
          <description>Описание строительного материала</description>
        </offer>
      </offers></shop>
    </yml_catalog>""".encode("utf-8")
    client = ShopFeedClient({"feed_url": "https://example.test/feed.xml"})

    with patch("shop_monitor.integrations.shop_feed.urllib.request.urlopen", return_value=FakeResponse(xml)):
        products = client.fetch_products()

    assert len(products) == 1
    assert products[0]["id"] == "123"
    assert products[0]["title"] == "Штукатурно-клеевая смесь"
    assert products[0]["price"] == "650"
    assert products[0]["image_count"] == 2
    assert products[0]["sku"] == "SKU-123"
    assert products[0]["category"] == "15"
    assert products[0]["status"] == "true"


def test_insales_feed_supports_vendor_model_offer():
    xml = """<yml_catalog><shop><offers>
      <offer id="77" available="true">
        <vendor>Litokol</vendor><model>Cottage 25 kg</model>
        <price>650</price><picture>https://cdn.example/a.jpg</picture>
      </offer>
    </offers></shop></yml_catalog>""".encode("utf-8")
    client = ShopFeedClient({"feed_url": "https://example.test/feed.xml"})

    with patch("shop_monitor.integrations.shop_feed.urllib.request.urlopen", return_value=FakeResponse(xml)):
        products = client.fetch_products()

    assert products[0]["title"] == "Cottage 25 kg"
    assert products[0]["image_count"] == 1


def test_feed_without_offers_is_reported_as_format_error():
    client = ShopFeedClient({"feed_url": "https://example.test/feed.xml"})
    with patch("shop_monitor.integrations.shop_feed.urllib.request.urlopen", return_value=FakeResponse(b"<root/>")):
        with pytest.raises(ApiError, match="neither YML <offer>"):
            client.fetch_products()


def test_feed_requires_https():
    with pytest.raises(ApiError, match="HTTPS"):
        ShopFeedClient({"feed_url": "http://example.test/feed.xml"})



def test_google_merchant_rss_feed_maps_product_fields_and_extra_images():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss xmlns:g="http://base.google.com/ns/1.0" version="2.0">
      <channel>
        <title>Stroy Materiali 24</title>
        <item>
          <g:id>sku-777</g:id>
          <g:title>Цементная смесь 25 кг</g:title>
          <link>https://stroy-materiali-24.ru/product/cement</link>
          <description>Сухая строительная смесь</description>
          <g:price>650 RUB</g:price>
          <g:image_link>https://cdn.example/main.jpg</g:image_link>
          <g:additional_image_link>https://cdn.example/side.jpg</g:additional_image_link>
          <g:availability>in stock</g:availability>
          <g:product_type>Строительные смеси</g:product_type>
          <g:mpn>SKU-777</g:mpn>
        </item>
      </channel>
    </rss>""".encode("utf-8")
    client = ShopFeedClient({"feed_url": "https://example.test/feed.xml"})

    with patch("shop_monitor.integrations.shop_feed.urllib.request.urlopen", return_value=FakeResponse(xml)):
        products = client.fetch_products()

    assert len(products) == 1
    assert products[0]["id"] == "sku-777"
    assert products[0]["title"] == "Цементная смесь 25 кг"
    assert products[0]["price"] == "650 RUB"
    assert products[0]["image_count"] == 2
    assert products[0]["url"] == "https://stroy-materiali-24.ru/product/cement"
    assert products[0]["status"] == "in stock"
    assert products[0]["category"] == "Строительные смеси"
    assert products[0]["sku"] == "SKU-777"
