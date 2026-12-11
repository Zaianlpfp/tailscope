"""Jupiter v6 quote — what a buy actually gets you (free, no key)."""

from __future__ import annotations

import os

import httpx

QUOTE_URL = os.environ.get("JUPITER_QUOTE_URL", "https://quote-api.jup.ag/v6/quote")
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


def quote_buy(token_mint: str, usd_in: float = 100.0) -> dict:
    """Quote buying `usd_in` dollars of `token_mint` with USDC."""
    amount = int(usd_in * 1_000_000)  # USDC has 6 decimals
    params = {
        "inputMint": USDC_MINT,
        "outputMint": token_mint,
        "amount": amount,
        "slippageBps": 50,
    }
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(QUOTE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
    return {
        "in_usd": usd_in,
        "out_amount": data.get("outAmount"),
        "price_impact_pct": float(data.get("priceImpactPct") or 0.0),
    }
