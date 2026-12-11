"""Same-band comparables from CoinGecko megafilter peer pools.

Pure functions: given peer pool attributes (reserve/volume) and this
token's figures, summarise where the token sits among peers in a similar
FDV band. Display/context only — comparables never change the score, so
a thin peer sample cannot distort the verdict.
"""

from __future__ import annotations

import statistics


def _floats(peers: list[dict], key: str) -> list[float]:
    out = []
    for p in peers:
        try:
            v = float(p.get(key) or 0)
        except (TypeError, ValueError):
            continue
        if v > 0:
            out.append(v)
    return out


def _percentile(values: list[float], x: float) -> float | None:
    if not values:
        return None
    below = sum(1 for v in values if v < x)
    return below / len(values) * 100


def summarise_peers(peers: list[dict], liquidity_usd: float, volume_24h_usd: float) -> dict | None:
    """Median peer liquidity/volume + this token's percentile among peers."""
    liqs = _floats(peers, "reserve_in_usd")
    vols = []
    for p in peers:
        vol = p.get("volume_usd") or {}
        try:
            v = float(vol.get("h24") or 0) if isinstance(vol, dict) else float(vol or 0)
        except (TypeError, ValueError):
            continue
        if v > 0:
            vols.append(v)
    if len(liqs) < 3:
        return None  # too thin a sample to say anything honest
    return {
        "peer_count": len(liqs),
        "median_liquidity_usd": statistics.median(liqs),
        "median_volume_24h_usd": statistics.median(vols) if vols else None,
        "liquidity_percentile": _percentile(liqs, liquidity_usd),
        "volume_percentile": _percentile(vols, volume_24h_usd) if vols else None,
        "source": "GET /onchain/pools/megafilter?networks=solana (FDV band 0.3x-3x)",
    }


def max_drawdown_pct(ohlcv: list) -> float | None:
    """Worst peak-to-trough drop (%) from OHLCV rows [ts,o,h,l,c,v]."""
    closes = []
    for row in ohlcv or []:
        try:
            closes.append(float(row[4]))
        except (TypeError, ValueError, IndexError):
            continue
    if len(closes) < 2:
        return None
    peak, worst = closes[0], 0.0
    for c in closes:
        peak = max(peak, c)
        if peak > 0:
            worst = max(worst, (peak - c) / peak * 100)
    return worst
