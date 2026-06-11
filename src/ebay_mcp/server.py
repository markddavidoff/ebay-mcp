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
async def get_item_detail(item_id: str) -> dict[str, Any]:
    """
    Fetch full detail for a single eBay listing.

    `item_id` is the eBay Item ID, e.g. "v1|123456789012|0". The Item ID is
    returned in the search_listings response under each item's `item_id` field.
    """
    client = await _get_client()
    raw = await client.get_item(item_id)
    return ItemDetail.from_api(raw).model_dump(mode="json", by_alias=False)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
