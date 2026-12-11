"""Minimal CoinGecko Pro API client (Analyst plan).

Base URL and auth per the Long Tail Builder Kit:
  base: https://pro-api.coingecko.com/api/v3
  auth header: x-cg-pro-api-key: <key>
Solana network id: "solana".

NOTE (M1): verify the onchain response shapes against the live API when
wiring the analyzer — attribute names for pools/OHLCV are taken from the
public docs and fail loudly here if they differ.
"""

from __future__ import annotations

import os

import httpx

BASE_URL = "https://pro-api.coingecko.com/api/v3"
NETWORK = "solana"


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, timeout: float = 30.0):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "")
        if not self.api_key:
            raise ValueError("COINGECKO_API_KEY is not set (see .env.example)")
        self._client = httpx.Client(
            base_url=BASE_URL,
            headers={"x-cg-pro-api-key": self.api_key, "accept": "application/json"},
            timeout=timeout,
        )

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = self._client.get(path, params=params or {})
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError(f"Unexpected response from {path}: {type(data)}")
        return data

    def token_info(self, address: str) -> dict:
        """Token metadata, market cap, FDV.

        GET /onchain/networks/{network}/tokens/{address}
        Returns the `attributes` object of the token.
        """
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{address}")["data"]["attributes"]

    def token_pools(self, address: str) -> list[dict]:
        """Pools for a token (liquidity, 24h volume, price change).

        GET /onchain/networks/{network}/tokens/{address}/pools
        """
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{address}/pools").get("data", [])

    def pool_ohlcv(self, pool_address: str, timeframe: str = "day", limit: int = 30) -> list:
        """OHLCV list for a pool: [timestamp, open, high, low, close, volume].

        GET /onchain/networks/{network}/pools/{pool}/ohlcv/{timeframe}
        """
        data = self._get(
            f"/onchain/networks/{NETWORK}/pools/{pool_address}/ohlcv/{timeframe}",
            params={"aggregate": 1, "limit": limit},
        )
        return data.get("data", {}).get("attributes", {}).get("ohlcv_list", [])

    def simple_price(self, coin_id: str) -> dict:
        """Current USD price + 24h change for a CoinGecko coin id."""
        return self._get("/simple/price", params={
            "ids": coin_id, "vs_currencies": "usd", "include_24hr_change": "true",
        })

    def token_info_meta(self, address: str) -> dict:
        """Security/metadata attributes: GT Score, holders, authorities.

        GET /onchain/networks/{network}/tokens/{address}/info
        Returns the `attributes` object (gt_score, holders.count,
        holders.distribution_percentage.top_10, mint_authority,
        freeze_authority, is_honeypot, developer_holding_percentage,
        categories). Holder data is beta per CoinGecko docs.
        """
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{address}/info")["data"]["attributes"]

    def top_holders(self, address: str, holders: int = 10) -> list:
        """Exact top holders (Analyst plan and above).

        GET /onchain/networks/{network}/tokens/{address}/top_holders
        Shape is parsed defensively by the caller.
        """
        data = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/top_holders",
            params={"holders": holders},
        )
        return data.get("data", [])

    def peer_pools(self, fdv_usd: float, page: int = 1) -> list[dict]:
        """Solana pools in a similar FDV band, for comparables (Analyst+).

        GET /onchain/pools/megafilter?networks=solana&fdv_usd_min&fdv_usd_max
        Band is 0.3x-3x the token's FDV. Returns pool attribute dicts.
        """
        if fdv_usd <= 0:
            return []
        data = self._get("/onchain/pools/megafilter", params={
            "networks": NETWORK,
            "fdv_usd_min": fdv_usd * 0.3,
            "fdv_usd_max": fdv_usd * 3,
            "sort": "h24_volume_usd_desc",
            "page": page,
        })
        return [p.get("attributes", {}) for p in data.get("data", [])]
