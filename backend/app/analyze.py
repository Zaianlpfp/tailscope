"""Rule-based scoring for TailScope.

Pure functions only: given a dict of fetched facts, return a scored
verdict. Every figure in the output cites the endpoint it came from, so
the memo is grounded by construction (no invented numbers).

Verdict bands on the 0-100 total score:
  >= 70 PASS, 40-69 CAUTION, < 40 AVOID.
"""

from __future__ import annotations

from datetime import datetime, timezone

PASS_MIN = 70
CAUTION_MIN = 40

CHECKS = [
    ("liquidity", "Liquidity & volume", 25),
    ("holders", "Holder concentration", 25),
    ("history", "Pool age & price history", 20),
    ("structure", "Market structure", 15),
    ("authorities", "Mint & freeze authority", 15),
]


def _band(score: float) -> str:
    if score >= PASS_MIN:
        return "PASS"
    if score >= CAUTION_MIN:
        return "CAUTION"
    return "AVOID"


def score_liquidity(facts: dict) -> dict:
    liq = float(facts.get("liquidity_usd") or 0)
    vol = float(facts.get("volume_24h_usd") or 0)
    if liq >= 500_000 and vol >= 100_000:
        pts, note = 25, f"Deep liquidity (${liq:,.0f}) with real 24h volume (${vol:,.0f})."
    elif liq >= 100_000 and vol >= 10_000:
        pts, note = 18, f"Workable liquidity (${liq:,.0f}); volume is thin (${vol:,.0f})."
    elif liq >= 10_000:
        pts, note = 10, f"Thin liquidity (${liq:,.0f}) — large orders will move the price."
    else:
        pts, note = 0, f"Almost no liquidity (${liq:,.0f}) — exit may be impossible."
    return {"id": "liquidity", "name": "Liquidity & volume", "score": pts, "max": 25,
            "detail": note, "source": "GET /onchain/networks/solana/tokens/{address}/pools"}


def score_holders(facts: dict) -> dict:
    top10 = facts.get("top10_pct")
    if top10 is None:
        return {"id": "holders", "name": "Holder concentration", "score": 12, "max": 25,
                "detail": "Top-holder data unavailable — scored neutral, verify manually.",
                "source": "Solana RPC getTokenLargestAccounts"}
    if top10 <= 20:
        pts, note = 25, f"Top 10 holders own {top10:.1f}% — well dispersed."
    elif top10 <= 40:
        pts, note = 18, f"Top 10 holders own {top10:.1f}% — moderate concentration."
    elif top10 <= 60:
        pts, note = 8, f"Top 10 holders own {top10:.1f}% — a few wallets can dump on you."
    else:
        pts, note = 0, f"Top 10 holders own {top10:.1f}% — extreme concentration."
    dev = facts.get("dev_holding_pct")
    if dev is not None:
        note += f" Developer wallet holds {dev:.1f}%."
        if dev > 20:
            pts = max(0, pts - 8)
            note += " That is a large insider position."
        elif dev > 5:
            pts = max(0, pts - 3)
    count = facts.get("holder_count")
    if count:
        note += f" {count:,} holders in total."
    return {"id": "holders", "name": "Holder concentration", "score": pts, "max": 25,
            "detail": note,
            "source": "Solana RPC getTokenLargestAccounts + CoinGecko token/info holders"}


def score_history(facts: dict) -> dict:
    age = facts.get("pool_age_days")
    chg = facts.get("price_change_24h_pct")
    if age is None:
        return {"id": "history", "name": "Pool age & price history", "score": 10, "max": 20,
                "detail": "Pool age unknown — scored neutral.",
                "source": "GET /onchain/networks/solana/pools/{pool}/ohlcv/day"}
    if age >= 90:
        pts, note = 20, f"Pool is {age:.0f} days old — it has survived."
    elif age >= 30:
        pts, note = 15, f"Pool is {age:.0f} days old."
    elif age >= 7:
        pts, note = 8, f"Pool is only {age:.0f} days old — very new."
    else:
        pts, note = 2, f"Pool is {age:.1f} days old — brand new, highest-risk window."
    if chg is not None and abs(chg) > 200:
        pts = max(0, pts - 5)
        note += f" 24h move {chg:+.0f}% is extreme."
    dd = facts.get("drawdown_30d_pct")
    if dd is not None:
        note += f" Worst 30d peak-to-trough drawdown {dd:.0f}%."
        if dd > 90:
            pts = max(0, pts - 5)
            note += " It has already collapsed once."
        elif dd > 75:
            pts = max(0, pts - 2)
    return {"id": "history", "name": "Pool age & price history", "score": pts, "max": 20,
            "detail": note, "source": "GET /onchain/networks/solana/pools/{pool}/ohlcv/day"}


def score_structure(facts: dict) -> dict:
    fdv = float(facts.get("fdv_usd") or 0)
    mcap = float(facts.get("market_cap_usd") or 0)
    pools = int(facts.get("pools_count") or 0)
    ratio = (mcap / fdv) if fdv > 0 and mcap > 0 else None
    # Upper bound 1.05, not 1.0: market cap can exceed FDV by a hair from
    # rounding/stale data (wSOL showed 1.001 on 11 Dec 2026).
    if ratio is not None and 0.5 <= ratio <= 1.05 and pools >= 2:
        pts, note = 15, f"FDV ${fdv:,.0f} vs market cap ${mcap:,.0f} looks sane; {pools} pools."
    elif ratio is not None and ratio < 0.2:
        pts, note = 5, f"Only {ratio:.0%} of supply is circulating (FDV ${fdv:,.0f}) — unlock overhang."
    elif pools == 0:
        pts, note = 0, "No pools found for this token."
    else:
        pts, note = 10, f"FDV ${fdv:,.0f}, market cap ${mcap:,.0f}, {pools} pool(s)."
    return {"id": "structure", "name": "Market structure", "score": pts, "max": 15,
            "detail": note, "source": "GET /onchain/networks/solana/tokens/{address}"}


def score_authorities(facts: dict) -> dict:
    # True = authority still live, False = renounced, None = unknown.
    mint = facts.get("mint_authority")
    freeze = facts.get("freeze_authority")
    if facts.get("is_honeypot") is True:
        return {"id": "authorities", "name": "Mint & freeze authority", "score": 0, "max": 15,
                "detail": "Flagged as a honeypot — buyers may not be able to sell.",
                "source": "CoinGecko token/info is_honeypot"}
    if mint is False and freeze is False:
        pts, note = 15, "Mint and freeze authority both renounced — supply can't be inflated or frozen."
    elif mint is True or freeze is True:
        live = [n for n, v in (("mint", mint), ("freeze", freeze)) if v is True]
        pts, note = 0, f"{' and '.join(live)} authority still live — the team can change the rules."
    else:
        pts, note = 7, "Authority status unknown — scored neutral, verify manually."
    return {"id": "authorities", "name": "Mint & freeze authority", "score": pts, "max": 15,
            "detail": note, "source": "Solana RPC getAccountInfo (mint account)"}


SCORERS = {
    "liquidity": score_liquidity,
    "holders": score_holders,
    "history": score_history,
    "structure": score_structure,
    "authorities": score_authorities,
}


def analyze(facts: dict) -> dict:
    """Score a token from fetched facts. Returns verdict + per-check detail."""
    checks = [SCORERS[cid](facts) for cid, _, _ in CHECKS]
    total = sum(c["score"] for c in checks)
    maximum = sum(c["max"] for c in checks)
    return {
        "verdict": _band(total),
        "score": total,
        "max_score": maximum,
        "checks": checks,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
