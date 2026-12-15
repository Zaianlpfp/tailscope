"""TailScope API — FastAPI service.

Endpoints:
  GET  /health
  POST /api/analyze            {"mint": "<solana mint>", "wallet": "<optional>"}
  GET  /api/blink/{mint}       Solana Action metadata
The single-page UI in ../frontend is served at / when present.

Every data source is fail-soft except the core CoinGecko token/pools
calls: a dead RPC or quote endpoint degrades that check to "unknown"
(scored neutral, labelled as such), never a hard crash and never a
silent pass.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .analyze import analyze
from .coingecko import CoinGeckoClient
from .comparables import max_drawdown_pct, summarise_peers
from .jupiter import quote_buy
from .memo import render_memo
from .solana import mint_authorities, top10_pct, wallet_balance

app = FastAPI(title="TailScope", version="0.2.0")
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


def _authority_flag(value) -> bool | None:
    """CoinGecko token/info reports authorities as 'yes'/'no'/null."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("yes", "true"):
            return True
        if v in ("no", "false"):
            return False
    return None


def _f(value) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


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
    price_usd = _f(info.get("price_usd")) or _f(top_pool.get("base_token_price_usd"))
    facts: dict = {
        "liquidity_usd": float(top_pool.get("reserve_in_usd") or 0),
        "volume_24h_usd": float(vol.get("h24") or 0),
        "fdv_usd": float(info.get("fdv_usd") or 0),
        "market_cap_usd": float(info.get("market_cap_usd") or 0),
        "pools_count": len(pools),
        "price_change_24h_pct": float(chg.get("h24") or 0),
        "price_usd": price_usd,
    }
    # Pool age uses the OLDEST pool, not the deepest one: the deepest pool
    # for a big token is often a brand-new concentrated-liquidity pool
    # (wSOL's deepest pool was 1.9 days old on 11 Dec 2026, which wrongly
    # scored a blue chip as "brand new"). Liquidity/volume still come from
    # the deepest pool above.
    oldest = _oldest_pool_created(pool_attrs)
    if oldest is not None:
        facts["pool_age_days"] = (datetime.now(timezone.utc) - oldest).total_seconds() / 86400

    # CoinGecko token/info: security flags, holder distribution, dev %.
    meta: dict = {}
    try:
        meta = cg.token_info_meta(mint)
    except Exception:
        meta = {}
    holders = meta.get("holders") or {}
    dist = holders.get("distribution_percentage") or {}
    facts["holder_count"] = holders.get("count")
    facts["dev_holding_pct"] = _f(meta.get("developer_holding_percentage"))
    honeypot = meta.get("is_honeypot")
    facts["is_honeypot"] = True if honeypot is True or str(honeypot).lower() == "yes" else None
    cg_top10 = _f(dist.get("top_10"))
    cg_authorities = {
        "mint_authority": _authority_flag(meta.get("mint_authority")),
        "freeze_authority": _authority_flag(meta.get("freeze_authority")),
    }

    # Solana RPC cross-check; CoinGecko fills gaps, disagreements surface.
    rpc_top10 = None
    rpc_authorities: dict = {}
    try:
        rpc_top10 = top10_pct(mint)
    except Exception:
        rpc_top10 = None
    try:
        rpc_authorities = mint_authorities(mint)
    except Exception:
        rpc_authorities = {}
    facts["top10_pct"] = rpc_top10 if rpc_top10 is not None else cg_top10
    facts["top10_source"] = "solana-rpc" if rpc_top10 is not None else (
        "coingecko-token-info" if cg_top10 is not None else None)
    for key in ("mint_authority", "freeze_authority"):
        rpc_v, cg_v = rpc_authorities.get(key), cg_authorities.get(key)
        facts[key] = rpc_v if rpc_v is not None else cg_v
        if rpc_v is not None and cg_v is not None and rpc_v != cg_v:
            facts[f"{key}_disagreement"] = {"solana_rpc": rpc_v, "coingecko": cg_v}

    # OHLCV drawdown on the deepest pool (history check).
    top_pool_addr = None
    for p in pools:
        if p.get("attributes") is top_pool:
            top_pool_addr = p.get("id", "").split("_", 1)[-1] or p.get("attributes", {}).get("address")
            break
    if top_pool_addr:
        try:
            facts["drawdown_30d_pct"] = max_drawdown_pct(cg.pool_ohlcv(top_pool_addr, "day", 30))
        except Exception:
            facts["drawdown_30d_pct"] = None

    # Comparables: peer pools in the same FDV band (context, not scored).
    comparables = None
    try:
        peers = cg.peer_pools(facts["fdv_usd"])
        comparables = summarise_peers(peers, facts["liquidity_usd"], facts["volume_24h_usd"])
    except Exception:
        comparables = None

    # Wallet exposure (read-only).
    wallet = None
    if req.wallet and req.wallet.strip():
        try:
            bal = wallet_balance(req.wallet.strip(), mint)
            wallet = {"address": req.wallet.strip(), **(bal or {"amount": None})}
            if bal and price_usd:
                wallet["value_usd"] = bal["amount"] * price_usd
            supply = _f(info.get("total_supply"))
            if bal and supply:
                wallet["pct_of_supply"] = bal["amount"] / supply * 100
        except Exception:
            wallet = {"address": req.wallet.strip(), "amount": None}

    result = analyze(facts)
    token = {
        "address": mint,
        "name": info.get("name") or meta.get("name"),
        "symbol": info.get("symbol") or meta.get("symbol"),
        "decimals": info.get("decimals") or meta.get("decimals"),
        "gt_score": _f(meta.get("gt_score")),
        "categories": meta.get("categories"),
    }
    try:
        quote = quote_buy(mint, token_decimals=token["decimals"])
    except Exception:
        quote = None
    memo = render_memo(token, result, quote, comparables, wallet)
    return {
        "facts": facts, "analysis": result, "memo": memo,
        "comparables": comparables, "quote": quote, "wallet": wallet,
    }


@app.get("/api/blink/{mint}")
def blink_meta(mint: str, request: Request) -> dict:
    """Solana Action metadata for 'check this token'.

    The check itself needs no signature, so there is no POST transaction
    to fake: the action links to the live UI pre-filled with the mint.
    """
    base = str(request.base_url).rstrip("/")
    return {
        "icon": f"{base}/icon.svg",
        "title": "TailScope — due diligence for this token",
        "description": "Run a sourced 5-check verdict on this Solana token.",
        "label": "Run the check",
        "links": {"actions": [{"label": "Run the check", "href": f"{base}/?mint={mint}"}]},
    }


_FRONTEND = next(
    (c for c in (Path(__file__).resolve().parents[2] / "frontend",
                 Path(__file__).resolve().parents[1] / "frontend") if c.is_dir()),
    Path(__file__).resolve().parents[2] / "frontend",
)
if _FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND), html=True), name="frontend")
