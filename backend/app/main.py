"""TailScope API — FastAPI service.

Endpoints:
  GET  /health
  POST /api/analyze            {"mint": "<solana mint>", "wallet": "<optional>"}
  GET  /api/blink/{mint}       Solana Action metadata (stretch, M3)
The single-page UI in ../frontend is served at / when present.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .analyze import analyze
from .coingecko import CoinGeckoClient
from .jupiter import quote_buy
from .memo import render_memo
from .solana import mint_authorities, top10_pct

app = FastAPI(title="TailScope", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    mint: str
    wallet: str | None = None


def _oldest_pool_created(pool_attrs: list[dict]) -> datetime | None:
    """Earliest pool_created_at across pools, or None if none parse."""
    dates = []
    for attrs in pool_attrs:
        raw = attrs.get("pool_created_at")
        if not raw:
            continue
        try:
            dates.append(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
        except ValueError:
            continue
    return min(dates) if dates else None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.post("/api/analyze")
def analyze_token(req: AnalyzeRequest) -> dict:
    mint = req.mint.strip()
    if len(mint) < 32:
        raise HTTPException(status_code=400, detail="Not a Solana mint address.")
    cg = CoinGeckoClient()
    try:
        info = cg.token_info(mint)
        pools = cg.token_pools(mint)
    except Exception as exc:  # noqa: BLE001 - surface upstream errors honestly
        raise HTTPException(status_code=502, detail=f"CoinGecko request failed: {exc}") from exc

    pool_attrs = [p.get("attributes", {}) for p in pools]
    top_pool = max(pool_attrs, key=lambda a: float(a.get("reserve_in_usd") or 0), default={})
    vol = top_pool.get("volume_usd") or {}
    chg = top_pool.get("price_change_percentage") or {}
    facts: dict = {
        "liquidity_usd": float(top_pool.get("reserve_in_usd") or 0),
        "volume_24h_usd": float(vol.get("h24") or 0),
        "fdv_usd": float(info.get("fdv_usd") or 0),
        "market_cap_usd": float(info.get("market_cap_usd") or 0),
        "pools_count": len(pools),
        "price_change_24h_pct": float(chg.get("h24") or 0),
    }
    # Pool age uses the OLDEST pool, not the deepest one: the deepest pool
    # for a big token is often a brand-new concentrated-liquidity pool
    # (wSOL's deepest pool was 1.9 days old on 11 Dec 2026, which wrongly
    # scored a blue chip as "brand new"). Liquidity/volume still come from
    # the deepest pool above.
    oldest = _oldest_pool_created(pool_attrs)
    if oldest is not None:
        facts["pool_age_days"] = (datetime.now(timezone.utc) - oldest).total_seconds() / 86400
    try:
        facts["top10_pct"] = top10_pct(mint)
        facts.update(mint_authorities(mint))
    except Exception:
        # Onchain reads are best-effort; missing data scores neutral in analyze().
        facts.setdefault("top10_pct", None)

    result = analyze(facts)
    token = {"address": mint, "name": info.get("name"), "symbol": info.get("symbol")}
    try:
        quote = quote_buy(mint)
    except Exception:
        quote = None
    memo = render_memo(token, result, quote)
    return {"facts": facts, "analysis": result, "memo": memo}


@app.get("/api/blink/{mint}")
def blink_meta(mint: str) -> dict:
    """Solana Action metadata for 'check this token'. POST is the M3 stretch."""
    return {
        "icon": "https://tailscope.example/icon.png",  # TODO (M3): host a real icon
        "title": "TailScope — due diligence for this token",
        "description": "Run a sourced 5-check verdict on this Solana token.",
        "label": "Run the check",
        "links": {"actions": [{"label": "Run the check", "href": f"/api/blink/{mint}/run"}]},
    }


_FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
if _FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND), html=True), name="frontend")
