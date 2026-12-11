"""Mock-based API tests: full /api/analyze flow with no network, no key.

Run:  .venv/bin/python tests/test_api_mock.py
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("no_proxy", "localhost,127.0.0.1")
for var in ("no_proxy", "NO_PROXY"):
    if os.environ.get(var):
        os.environ[var] = ",".join(
            p for p in os.environ[var].split(",") if "[" not in p)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.comparables import max_drawdown_pct, summarise_peers  # noqa: E402

MINT = "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"


class FakeCoinGecko:
    def token_info(self, address):
        return {"name": "Jupiter", "symbol": "JUP", "decimals": 6,
                "fdv_usd": "1000000000", "market_cap_usd": "800000000",
                "price_usd": "0.5", "total_supply": "2000000000"}

    def token_pools(self, address):
        return [{"id": "solana_pooladdr1", "attributes": {
            "reserve_in_usd": "5000000", "volume_usd": {"h24": "900000"},
            "price_change_percentage": {"h24": "2.5"},
            "pool_created_at": "2024-01-31T00:00:00Z",
            "base_token_price_usd": "0.5"}}]

    def token_info_meta(self, address):
        return {"gt_score": 88.0, "mint_authority": "no", "freeze_authority": "no",
                "is_honeypot": "no", "developer_holding_percentage": "1.2",
                "holders": {"count": 123456,
                            "distribution_percentage": {"top_10": "18.5"}}}

    def pool_ohlcv(self, pool, timeframe="day", limit=30):
        return [[1, 1, 1, 1, 1.0, 10], [2, 1, 1, 1, 0.5, 10], [3, 1, 1, 1, 0.8, 10]]

    def peer_pools(self, fdv):
        return [{"reserve_in_usd": str(v), "volume_usd": {"h24": str(v / 5)}}
                for v in (100_000, 500_000, 1_000_000, 9_000_000)]


def run():
    main.CoinGeckoClient = FakeCoinGecko
    main.top10_pct = lambda mint: 15.0
    main.mint_authorities = lambda mint: {"mint_authority": False, "freeze_authority": False}
    main.wallet_balance = lambda wallet, mint: {"amount": 2000.0, "accounts": 1}
    main.quote_buy = lambda mint, token_decimals=None: {
        "in_usd": 100.0, "out_amount": 199.0, "out_amount_raw": "199000000",
        "price_impact_pct": 0.1, "sell_back_usd": 98.5, "round_trip_loss_pct": 1.5}
    client = TestClient(main.app)

    assert client.get("/health").json()["status"] == "ok"
    r = client.post("/api/analyze", json={"mint": MINT, "wallet": "W" * 40})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["memo"]["verdict"] == "PASS", data["memo"]
    assert data["comparables"]["peer_count"] == 4
    assert data["wallet"]["value_usd"] == 1000.0
    assert "round-trip" in data["memo"]["text"]
    assert "Comparables" in data["memo"]["text"]
    assert "Your exposure" in data["memo"]["text"]
    assert data["facts"]["drawdown_30d_pct"] == 50.0

    # RPC down: CoinGecko token/info fills holders/authorities (no crash).
    def boom(*a, **k):
        raise RuntimeError("rpc blocked")
    main.top10_pct = boom
    main.mint_authorities = boom
    main.wallet_balance = boom
    r = client.post("/api/analyze", json={"mint": MINT, "wallet": "W" * 40})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["facts"]["top10_pct"] == 18.5
    assert data["facts"]["top10_source"] == "coingecko-token-info"
    assert data["facts"]["mint_authority"] is False
    assert "unknown, not zero" in data["memo"]["text"]

    # Bad mint rejected; blink metadata points at the UI.
    assert client.post("/api/analyze", json={"mint": "short"}).status_code == 400
    blink = client.get(f"/api/blink/{MINT}").json()
    assert blink["icon"].endswith("/icon.svg") and MINT in blink["links"]["actions"][0]["href"]

    # Pure helpers.
    assert summarise_peers([], 1, 1) is None
    assert max_drawdown_pct([[0, 0, 0, 0, 10, 0], [0, 0, 0, 0, 1, 0]]) == 90.0
    print("all mock API tests passed")


if __name__ == "__main__":
    run()
