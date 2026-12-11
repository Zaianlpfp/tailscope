"""Tests for the pure scoring logic (no network, no API key needed).

Run:  python3 tests/test_analyze.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.analyze import analyze  # noqa: E402


def test_healthy_token_passes():
    facts = {
        "liquidity_usd": 800_000, "volume_24h_usd": 250_000,
        "top10_pct": 12.0, "pool_age_days": 120, "price_change_24h_pct": 5.0,
        "fdv_usd": 5_000_000, "market_cap_usd": 4_500_000, "pools_count": 3,
        "mint_authority": False, "freeze_authority": False,
    }
    r = analyze(facts)
    assert r["verdict"] == "PASS", r
    assert r["score"] == 100, r


def test_ruggy_token_avoid():
    facts = {
        "liquidity_usd": 3_000, "volume_24h_usd": 500,
        "top10_pct": 88.0, "pool_age_days": 0.5, "price_change_24h_pct": 400.0,
        "fdv_usd": 100_000_000, "market_cap_usd": 2_000_000, "pools_count": 1,
        "mint_authority": True, "freeze_authority": True,
    }
    r = analyze(facts)
    assert r["verdict"] == "AVOID", r
    assert r["score"] == 5, r


def test_mid_token_caution():
    facts = {
        "liquidity_usd": 150_000, "volume_24h_usd": 20_000,
        "top10_pct": 35.0, "pool_age_days": 20, "price_change_24h_pct": -12.0,
        "fdv_usd": 8_000_000, "market_cap_usd": 5_000_000, "pools_count": 2,
        "mint_authority": False, "freeze_authority": None,
    }
    r = analyze(facts)
    assert r["verdict"] == "CAUTION", r
    assert r["score"] == 66, r


def test_missing_data_does_not_crash():
    # Empty facts: liquidity 0, holders neutral 12, history neutral 10,
    # structure 0 (no pools), authorities neutral 7 -> 29, AVOID.
    r = analyze({})
    assert r["verdict"] == "AVOID", r
    assert r["score"] == 29, r


if __name__ == "__main__":
    test_healthy_token_passes()
    test_ruggy_token_avoid()
    test_mid_token_caution()
    test_missing_data_does_not_crash()
    print("all analyze tests passed")
