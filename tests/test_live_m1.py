"""Live M1 test for TailScope (needs network + COINGECKO_API_KEY in env).

Run:  COINGECKO_API_KEY=<key> .venv/bin/python tests/test_live_m1.py
The key is NEVER printed, stored, or committed. It is read from the
environment only, exactly like the real service does.

Tests the real CoinGeckoClient + Solana RPC + Jupiter quote against live
data for 3 real tokens, then runs the full analyze() + memo path the same
way backend/app/main.py builds its facts. A bogus mint checks the error
path. Exit code 0 = all live shapes match what the code expects.
"""

import os
import sys
import traceback

# Sandbox quirk (11 Dec 2026): this VM's no_proxy contains "[::1]", which
# httpx 0.29.0 fails to parse as a URL pattern ("Invalid port: ':1]'").
# Strip bracketed entries before httpx reads the env. The app itself keeps
# default proxy handling (correct on Render / a judge's machine).
for _k in ("no_proxy", "NO_PROXY"):
    _v = os.environ.get(_k, "")
    if "[" in _v:
        os.environ[_k] = ",".join(p for p in _v.split(",") if "[" not in p)
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.analyze import analyze  # noqa: E402
from app.coingecko import CoinGeckoClient  # noqa: E402
from app.jupiter import quote_buy  # noqa: E402
from app.memo import render_memo  # noqa: E402
from app.solana import mint_authorities, top10_pct  # noqa: E402

WSOL = "So11111111111111111111111111111111111111112"
JUP = "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"
BONK = "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"
BOGUS = "11111111111111111111111111111111"

TOKENS = [("Wrapped SOL (blue chip)", WSOL), ("Jupiter (legit long-tail)", JUP), ("BONK (meme, high volume)", BONK)]


def build_facts_live(cg, mint):
    """Same facts-building as backend/app/main.py analyze_token()."""
    info = cg.token_info(mint)
    pools = cg.token_pools(mint)
    pool_attrs = [p.get("attributes", {}) for p in pools]
    top_pool = max(pool_attrs, key=lambda a: float(a.get("reserve_in_usd") or 0), default={})
    vol = top_pool.get("volume_usd") or {}
    chg = top_pool.get("price_change_percentage") or {}
    facts = {
        "liquidity_usd": float(top_pool.get("reserve_in_usd") or 0),
        "volume_24h_usd": float(vol.get("h24") or 0),
        "fdv_usd": float(info.get("fdv_usd") or 0),
        "market_cap_usd": float(info.get("market_cap_usd") or 0),
        "pools_count": len(pools),
        "price_change_24h_pct": float(chg.get("h24") or 0),
        "top_pool_address": top_pool.get("address"),
        "token_name": info.get("name"),
        "token_symbol": info.get("symbol"),
        "pool_created_at": top_pool.get("pool_created_at"),
    }
    created = [a.get("pool_created_at") for a in pool_attrs if a.get("pool_created_at")]
    if created:
        # Oldest pool, not the deepest: see main.py (wSOL lesson, 11 Dec 2026).
        oldest = min(datetime.fromisoformat(str(c).replace("Z", "+00:00")) for c in created)
        facts["pool_age_days"] = (datetime.now(timezone.utc) - oldest).total_seconds() / 86400
    return facts, info, top_pool


def main():
    failures = []
    cg = CoinGeckoClient()  # raises if COINGECKO_API_KEY missing

    # 0. /ping + simple price (key validity, already verified 11 Dec 00:30 WIB)
    price = cg.simple_price("solana")
    sol = price.get("solana", {})
    print(f"[ping] simple_price solana: ${sol.get('usd')} (24h {sol.get('usd_24h_change')}%)")
    assert sol.get("usd"), "simple_price returned no USD price"

    for label, mint in TOKENS:
        print(f"\n=== {label} {mint[:8]}... ===")
        try:
            facts, info, top_pool = build_facts_live(cg, mint)
        except Exception:
            print("CoinGecko fetch FAILED:")
            traceback.print_exc()
            failures.append((label, "coingecko fetch"))
            continue
        print(f"token: {facts['token_name']} ({facts['token_symbol']}) "
              f"mcap=${facts['market_cap_usd']:,.0f} fdv=${facts['fdv_usd']:,.0f}")
        print(f"pools: {facts['pools_count']} top_pool={facts['top_pool_address']} "
              f"liq=${facts['liquidity_usd']:,.0f} vol24h=${facts['volume_24h_usd']:,.0f} "
              f"chg24h={facts['price_change_24h_pct']:+.1f}% created={facts['pool_created_at']}")
        print(f"pool attr keys: {sorted(top_pool.keys())}")

        # OHLCV shape check on the top pool
        try:
            ohlcv = cg.pool_ohlcv(facts["top_pool_address"], limit=5)
            print(f"ohlcv rows: {len(ohlcv)} first={ohlcv[0] if ohlcv else None}")
            assert isinstance(ohlcv, list) and (not ohlcv or len(ohlcv[0]) == 6), "ohlcv shape wrong"
        except Exception:
            print("OHLCV FAILED:")
            traceback.print_exc()
            failures.append((label, "ohlcv"))

        # Solana RPC (best-effort; code scores neutral if it fails)
        try:
            facts["top10_pct"] = top10_pct(mint)
            facts.update(mint_authorities(mint))
            print(f"solana: top10={facts['top10_pct']:.1f}% mint_auth={facts['mint_authority']} "
                  f"freeze_auth={facts['freeze_authority']}")
        except Exception:
            print("Solana RPC FAILED (scored neutral):")
            traceback.print_exc()
            facts.setdefault("top10_pct", None)

        # Jupiter quote (best-effort)
        try:
            q = quote_buy(mint)
            print(f"jupiter $100 USDC -> out={q['out_amount']} impact={q['price_impact_pct']}%")
        except Exception:
            print("Jupiter quote FAILED (memo continues without it):")
            traceback.print_exc()
            q = None

        result = analyze(facts)
        token = {"address": mint, "name": facts["token_name"], "symbol": facts["token_symbol"]}
        memo = render_memo(token, result, q)
        print(f"VERDICT: {result['verdict']} {result['score']}/{result['max_score']}")
        for c in result["checks"]:
            print(f"  {c['id']:12s} {c['score']:>2}/{c['max']:<2} {c['detail']}")
        print("--- memo ---")
        print(memo)
        print("--- end memo ---")

    # Bogus mint: must fail loudly (502 path in main.py), not crash weirdly
    print(f"\n=== Bogus mint {BOGUS} (error path) ===")
    try:
        build_facts_live(cg, BOGUS)
        print("UNEXPECTED: bogus mint returned data")
        failures.append(("bogus", "expected failure, got data"))
    except Exception as exc:
        print(f"failed as expected: {type(exc).__name__}: {exc}")

    print(f"\nM1 live test: {len(failures)} failures: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
