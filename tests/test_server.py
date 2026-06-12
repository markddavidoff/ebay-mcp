from __future__ import annotations

import os

import httpx
import pytest
import respx

from ebay_mcp.ebay_client import EBAY_BASE, EBAY_OAUTH_URL, EbayClient
from ebay_mcp.models import ItemDetail, ListingSummary


TOKEN_RESP = {"access_token": "fake-token", "expires_in": 7200, "token_type": "Bearer"}


def _search_resp() -> dict:
    return {
        "total": 1,
        "href": "https://example.com",
        "itemSummaries": [
            {
                "itemId": "v1|1234|0",
                "legacyItemId": "1234",
                "title": "Sony WH-1000XM5",
                "price": {"value": "299.99", "currency": "USD"},
                "condition": "New",
                "conditionId": "1000",
                "seller": {"username": "audiomart", "feedbackScore": 12345, "feedbackPercentage": "99.8"},
                "topRatedBuyingExperience": True,
                "itemLocation": {"country": "US", "postalCode": "94107"},
                "shippingOptions": [
                    {"shippingCost": {"value": "0.00", "currency": "USD"}, "shippingCostType": "FIXED"}
                ],
                "buyingOptions": ["FIXED_PRICE"],
                "categories": [{"categoryId": "112529", "categoryName": "Headphones"}],
                "image": {"imageUrl": "https://example.com/i.jpg"},
                "itemWebUrl": "https://ebay.com/itm/1234",
            }
        ],
    }


def _item_resp() -> dict:
    return {
        "itemId": "v1|1234|0",
        "title": "Sony WH-1000XM5",
        "shortDescription": "Noise-cancelling headphones",
        "description": "Long description here.",
        "price": {"value": "299.99", "currency": "USD"},
        "condition": "New",
        "seller": {"username": "audiomart", "feedbackScore": 12345, "feedbackPercentage": "99.8"},
        "topRatedBuyingExperience": True,
        "itemLocation": {"country": "US", "postalCode": "94107"},
        "image": {"imageUrl": "https://example.com/i.jpg"},
        "additionalImages": [{"imageUrl": "https://example.com/a.jpg"}, {"imageUrl": "https://example.com/b.jpg"}],
        "itemWebUrl": "https://ebay.com/itm/1234",
        "categories": [{"categoryId": "112529", "categoryName": "Headphones"}],
        "shippingOptions": [
            {
                "shippingCost": {"value": "12.50", "currency": "USD"},
                "shippingCostType": "FIXED",
                "type": "Standard Shipping",
                "shippingCarrierCode": "USPS",
                "shippingServiceCode": "USPS Priority Mail",
                "minEstimatedDeliveryDate": "2026-06-15T07:00:00.000Z",
                "maxEstimatedDeliveryDate": "2026-06-18T07:00:00.000Z",
            }
        ],
        "returnTerms": {
            "returnsAccepted": True,
            "refundMethod": "MONEY_BACK",
            "returnPeriod": {"value": 30, "unit": "CALENDAR_DAY"},
            "returnShippingCostPayer": "BUYER",
        },
        "buyingOptions": ["FIXED_PRICE"],
        "marketingPrice": {
            "originalPrice": {"value": "399.99", "currency": "USD"},
            "discountAmount": {"value": "100.00", "currency": "USD"},
            "discountPercentage": "25",
        },
        "localizedAspects": [
            {"type": "STRING", "name": "Brand", "value": "Sony"},
            {"type": "STRING", "name": "Color", "value": "Black"},
        ],
        "brand": "Sony",
        "mpn": "WH1000XM5",
        "legacyItemId": "1234",
    }


@pytest.fixture
def mock_ebay():
    with respx.mock(base_url="https://api.ebay.com", assert_all_called=False) as m:
        m.post(EBAY_OAUTH_URL, name="token").respond(200, json=TOKEN_RESP)
        m.get(f"{EBAY_BASE}/item_summary/search", name="search").respond(200, json=_search_resp())
        m.get(f"{EBAY_BASE}/item/v1|1234|0", name="item").respond(200, json=_item_resp())
        yield m


@pytest.mark.asyncio
async def test_search_returns_full_fields(mock_ebay):
    client = EbayClient("id", "secret")
    try:
        raw = await client.search("Sony WH-1000XM5", limit=10)
    finally:
        await client.aclose()
    listing = ListingSummary.from_api(raw["itemSummaries"][0])
    assert listing.title.startswith("Sony")
    assert listing.condition == "New"
    assert listing.seller.feedback_score == 12345
    assert listing.seller.feedback_percentage == "99.8"
    assert listing.top_rated_buying_experience is True
    assert listing.item_location.country == "US"
    assert listing.image_url == "https://example.com/i.jpg"
    assert listing.categories[0].category_name == "Headphones"


@pytest.mark.asyncio
async def test_get_item_detail_flattens_images(mock_ebay):
    client = EbayClient("id", "secret")
    try:
        raw = await client.get_item("v1|1234|0")
    finally:
        await client.aclose()
    detail = ItemDetail.from_api(raw)
    assert detail.title == "Sony WH-1000XM5"
    assert detail.image_url == "https://example.com/i.jpg"
    assert detail.additional_images == ["https://example.com/a.jpg", "https://example.com/b.jpg"]
    assert detail.seller.username == "audiomart"
    assert detail.shipping_options[0].shipping_cost.value == "12.50"
    assert detail.shipping_options[0].shipping_carrier_code == "USPS"
    assert detail.shipping_options[0].min_estimated_delivery_date.startswith("2026-06-15")
    assert detail.return_terms.returns_accepted is True
    assert detail.return_terms.return_shipping_cost_payer == "BUYER"
    assert detail.buying_options == ["FIXED_PRICE"]
    assert detail.marketing_price.original_price.value == "399.99"
    assert detail.marketing_price.discount_percentage == "25"
    assert detail.brand == "Sony"
    assert detail.legacy_item_id == "1234"
    assert any(a.name == "Color" and a.value == "Black" for a in detail.localized_aspects)


@pytest.mark.asyncio
async def test_token_cached_across_requests(mock_ebay):
    client = EbayClient("id", "secret")
    try:
        await client.search("a", limit=1)
        await client.search("b", limit=1)
    finally:
        await client.aclose()
    # Token endpoint should be hit exactly once.
    assert mock_ebay["token"].call_count == 1
