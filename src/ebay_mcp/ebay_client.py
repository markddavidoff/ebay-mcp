from __future__ import annotations

import asyncio
import base64
import os
import time
from typing import Any

import httpx

EBAY_OAUTH_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_BASE = "https://api.ebay.com/buy/browse/v1"
SCOPE = "https://api.ebay.com/oauth/api_scope"


class EbayClient:
    def __init__(self, client_id: str, client_secret: str, *, marketplace: str = "EBAY_US"):
        self._client_id = client_id
        self._client_secret = client_secret
        self._marketplace = marketplace
        self._token: str | None = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(15.0))

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _token_or_refresh(self) -> str:
        async with self._lock:
            now = time.time()
            if self._token and now < self._expires_at - 60:
                return self._token
            basic = base64.b64encode(
                f"{self._client_id}:{self._client_secret}".encode()
            ).decode()
            resp = await self._http.post(
                EBAY_OAUTH_URL,
                headers={
                    "Authorization": f"Basic {basic}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={"grant_type": "client_credentials", "scope": SCOPE},
            )
            resp.raise_for_status()
            body = resp.json()
            self._token = body["access_token"]
            self._expires_at = now + int(body.get("expires_in", 7200))
            return self._token

    async def _request(self, path: str, *, params: dict[str, Any] | None = None) -> dict:
        token = await self._token_or_refresh()
        resp = await self._http.get(
            f"{EBAY_BASE}{path}",
            params=params,
            headers={
                "Authorization": f"Bearer {token}",
                "X-EBAY-C-MARKETPLACE-ID": self._marketplace,
                "Accept": "application/json",
            },
        )
        if resp.status_code in (401, 403):
            # Force token refresh once and retry.
            self._token = None
            token = await self._token_or_refresh()
            resp = await self._http.get(
                f"{EBAY_BASE}{path}",
                params=params,
                headers={
                    "Authorization": f"Bearer {token}",
                    "X-EBAY-C-MARKETPLACE-ID": self._marketplace,
                    "Accept": "application/json",
                },
            )
        resp.raise_for_status()
        return resp.json()

    async def search(
        self,
        query: str,
        *,
        limit: int = 10,
        sort: str | None = None,
        condition: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        category_id: str | None = None,
    ) -> dict:
        params: dict[str, Any] = {"q": query, "limit": str(max(1, min(200, limit)))}
        if sort:
            params["sort"] = sort
        if category_id:
            params["category_ids"] = category_id
        filters: list[str] = []
        if condition:
            filters.append(f"conditions:{{{condition}}}")
        if min_price is not None or max_price is not None:
            lo = f"{min_price}" if min_price is not None else ""
            hi = f"{max_price}" if max_price is not None else ""
            filters.append(f"price:[{lo}..{hi}],priceCurrency:USD")
        if filters:
            params["filter"] = ",".join(filters)
        return await self._request("/item_summary/search", params=params)

    async def get_item(self, item_id: str) -> dict:
        return await self._request(f"/item/{item_id}")


def client_from_env() -> EbayClient:
    cid = os.environ.get("EBAY_CLIENT_ID") or os.environ["CLIENT_ID"]
    cs = os.environ.get("EBAY_CLIENT_SECRET") or os.environ["CLIENT_SECRET"]
    return EbayClient(cid, cs)
