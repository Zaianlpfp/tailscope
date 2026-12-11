"""Jupiter v6 quote — what a buy gets you, and whether you can exit.

Buy quote: $100 of USDC -> token. Sell-back quote: that token amount ->
USDC again. The round-trip loss is live sellability evidence (the honest
equivalent of an LP-lock check: if you cannot sell, the quote fails or
the round trip bleeds). Free, no key.
"""

from __future__ import annotations

import os

import httpx

QUOTE_URL = os.environ.get("JUPITER_QUOTE_URL", "https://quote-api.jup.ag/v6/quote")
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
USDC_DECIMALS = 6


def _quote(input_mint: str, output_mint: str, amount: int) -> dict:
    params = {
        "inputMint": input_mint,
        "outputMint": output_mint,
        "amount": amount,
        "slippageBps": 50,
    }
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(QUOTE_URL, params=params)
        resp.raise_for_status()
        return resp.json()


def quote_buy(token_mint: str, usd_in: float = 100.0, token_decimals: int | None = None) -> dict:
    """Quote buying `usd_in` dollars of `token_mint`, then selling it back."""
    amount_in = int(usd_in * 10**USDC_DECIMALS)
    buy = _quote(USDC_MINT, token_mint, amount_in)
    out_raw = int(buy.get("outAmount") or 0)
    result = {
        "in_usd": usd_in,
        "out_amount_raw": str(out_raw),
        "out_amount": (out_raw / 10**token_decimals) if token_decimals is not None else None,
        "price_impact_pct": float(buy.get("priceImpactPct") or 0.0),
        "sell_back_usd": None,
        "round_trip_loss_pct": None,
    }
    if out_raw > 0:
        try:
            sell = _quote(token_mint, USDC_MINT, out_raw)
            back = int(sell.get("outAmount") or 0) / 10**USDC_DECIMALS
            result["sell_back_usd"] = back
            result["round_trip_loss_pct"] = (1 - back / usd_in) * 100 if usd_in else None
        except Exception:
            # No sell route is itself a finding; caller renders it as such.
            result["sell_back_usd"] = 0.0
            result["round_trip_loss_pct"] = 100.0
    return result
