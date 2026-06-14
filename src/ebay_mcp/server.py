from __future__ import annotations

import asyncio
from typing import Any

from mcp.server.fastmcp import FastMCP

from .ebay_client import client_from_env
from .models import ConditionFilter, ItemDetail, ListingSummary, SortMode

mcp = FastMCP("ebay-mcp")
_client_lock = asyncio.Lock()
_client = None


async def _get_client():
    global _client
    async with _client_lock:
        if _client is None:
            _client = client_from_env()
        return _client


@mcp.tool()
async def search_listings(
    query: str,
    limit: int = 10,
    sort: SortMode | None = None,
    condition: ConditionFilter | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    category_id: str | None = None,
    delivery_country: str | None = None,
    delivery_postal_code: str | None = None,
) -> dict[str, Any]:
    """
    Search active eBay listings via the Browse API.

    Returns up to `limit` items (default 10, max 200). Each item includes
    title, price, condition, seller (username + feedback), shipping options,
    item location, top-rated flag, and the listing URL.

    sort:
      - "price"           lowest price first
      - "-price"          highest price first
      - "newlyListed"     most recently listed
      - "endingSoonest"   ending soonest (auctions)
      - "distance"        nearest first (requires postal code; not used here)
    condition: NEW, USED, or UNSPECIFIED

    delivery_country / delivery_postal_code: buyer's destination, used to
    resolve calculated/freight shipping costs in `shipping_options`. Without
    them, items with non-flat-rate shipping return a cost of `null` or the
    seller's origin estimate. Use ISO country code (e.g. "US") and a postal
    code (e.g. "94107"). For US-only price comparison, supply both.
    """
    client = await _get_client()
    raw = await client.search(
        query,
        limit=limit,
        sort=sort,
        condition=condition,
        min_price=min_price,
        max_price=max_price,
        category_id=category_id,
        delivery_country=delivery_country,
        delivery_postal_code=delivery_postal_code,
    )
    items = raw.get("itemSummaries") or []
    parsed = [ListingSummary.from_api(it).model_dump(mode="json", by_alias=False) for it in items]
    return {
        "total": raw.get("total", len(parsed)),
        "returned": len(parsed),
        "items": parsed,
        "href": raw.get("href"),
    }


@mcp.tool()
async def get_item_detail(
    item_id: str,
    delivery_country: str | None = None,
    delivery_postal_code: str | None = None,
) -> dict[str, Any]:
    """
    Fetch full detail for a single eBay listing.

    `item_id` is the eBay Item ID, e.g. "v1|123456789012|0". The Item ID is
    returned in the search_listings response under each item's `item_id` field.

    delivery_country / delivery_postal_code: buyer's destination. Required to
    get an accurate cost for calculated or freight shipping; pass both when
    doing price comparisons. ISO country code (e.g. "US") and postal code
    (e.g. "94107").
    """
    client = await _get_client()
    raw = await client.get_item(
        item_id,
        delivery_country=delivery_country,
        delivery_postal_code=delivery_postal_code,
    )
    return ItemDetail.from_api(raw).model_dump(mode="json", by_alias=False)


@mcp.tool()
async def get_shipping_quote(
    item_id: str,
    delivery_country: str,
    delivery_postal_code: str,
) -> dict[str, Any]:
    """
    Resolve shipping cost for a single eBay item at a buyer destination.

    Calls the Browse API with the destination context so calculated/freight
    shipping options return concrete costs. Returns a compact payload focused
    on landed-price comparison — no description, images, or aspects.

    Fields:
      - item_id, title, price
      - cheapest_shipping_cost, shipping_cost_resolved, total_landed_price
      - shipping_options: full list with carrier, service, ETA, cost
      - item_location: seller origin
    """
    client = await _get_client()
    raw = await client.get_item(
        item_id,
        delivery_country=delivery_country,
        delivery_postal_code=delivery_postal_code,
    )
    detail = ItemDetail.from_api(raw)
    return {
        "item_id": detail.item_id,
        "title": detail.title,
        "price": detail.price.model_dump(mode="json"),
        "cheapest_shipping_cost": detail.cheapest_shipping_cost.model_dump(mode="json") if detail.cheapest_shipping_cost else None,
        "shipping_cost_resolved": detail.shipping_cost_resolved,
        "total_landed_price": detail.total_landed_price.model_dump(mode="json") if detail.total_landed_price else None,
        "shipping_options": [opt.model_dump(mode="json", by_alias=False) for opt in detail.shipping_options],
        "item_location": detail.item_location.model_dump(mode="json", by_alias=False) if detail.item_location else None,
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
