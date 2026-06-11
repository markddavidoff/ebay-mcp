# ebay-mcp

Personal FastMCP server for the eBay Browse API. Used by
[mcp-servers](https://github.com/markddavidoff/mcp-servers) as a remote MCP server.

## What it exposes

- `search_listings(query, limit, sort, condition, min_price, max_price, category_id)` — eBay Browse search with full field projection (title, price, condition, seller feedback, shipping, location, top-rated flag, listing URL, etc.).
- `get_item_detail(item_id)` — full item detail for a single listing.

## Auth

Reads `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET` from env. Uses eBay's OAuth 2.0
client-credentials flow against the **Production** Browse API. Cache one token
in-process; refreshes ~60s before expiry.

## Local dev

```
pip install -e ".[dev]"
EBAY_CLIENT_ID=... EBAY_CLIENT_SECRET=... python -m ebay_mcp.server
```

Run tests: `pytest`.

## License

MIT.
