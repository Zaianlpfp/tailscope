"""Render a short, sourced memo from an analysis result.

The memo is templated from scored rules only — no LLM, no invented
numbers. Every line cites the source of its figures. Unknowns are
labelled unknown, never silently treated as a pass.
"""

from __future__ import annotations


def _fmt_amount(x: float | None) -> str:
    if x is None:
        return "an unknown amount of"
    if x >= 1000:
        return f"{x:,.0f}"
    if x >= 1:
        return f"{x:,.2f}"
    return f"{x:.6g}"


def render_memo(token: dict, analysis: dict, quote: dict | None = None,
                comparables: dict | None = None, wallet: dict | None = None) -> dict:
    verdict = analysis["verdict"]
    score = analysis["score"]
    name = token.get("name") or token.get("symbol") or token.get("address", "?")
    symbol = token.get("symbol") or ""
    headline = {
        "PASS": f"{name} ({symbol}) passes the checks — {score}/100.",
        "CAUTION": f"{name} ({symbol}) is a maybe — {score}/100. Size it like a gamble.",
        "AVOID": f"{name} ({symbol}) fails the checks — {score}/100. Walk away.",
    }[verdict]
    lines = [headline, ""]
    for c in analysis["checks"]:
        lines.append(f"- {c['name']} ({c['score']}/{c['max']}): {c['detail']} [{c['source']}]")
    if token.get("gt_score") is not None:
        lines.append(
            f"- Context: GeckoTerminal GT Score {token['gt_score']:.0f}/100 "
            f"(shown for reference, not blended into our score). "
            f"[CoinGecko token/info gt_score]"
        )
    if comparables:
        lines.append("")
        lines.append(
            f"Comparables: vs {comparables['peer_count']} Solana pools in the same "
            f"FDV band (median liquidity ${comparables['median_liquidity_usd']:,.0f}), "
            f"this token's liquidity sits at the "
            f"{comparables['liquidity_percentile']:.0f}th percentile. "
            f"[{comparables['source']}]"
        )
    if quote:
        lines.append("")
        lines.append(
            f"Exit check: ${quote['in_usd']:.0f} in would get "
            f"~{_fmt_amount(quote.get('out_amount'))} {symbol} "
            f"({quote['price_impact_pct']:.2f}% price impact)"
            + (
                f"; selling it straight back returns "
                f"${quote['sell_back_usd']:,.2f} "
                f"({quote['round_trip_loss_pct']:.1f}% round-trip loss)."
                if quote.get("sell_back_usd") is not None
                else "; no sell-back quote was available."
            )
            + " [Jupiter v6 quote]"
        )
    if wallet:
        lines.append("")
        if wallet.get("amount") is not None:
            lines.append(
                f"Your exposure: this wallet holds {_fmt_amount(wallet['amount'])} "
                f"{symbol}"
                + (f" (~${wallet['value_usd']:,.2f})" if wallet.get("value_usd") is not None else "")
                + (f", {wallet['pct_of_supply']:.3f}% of supply" if wallet.get("pct_of_supply") is not None else "")
                + ". [Solana RPC getTokenAccountsByOwner]"
            )
        else:
            lines.append("Your exposure: wallet balance could not be read — unknown, not zero. "
                         "[Solana RPC getTokenAccountsByOwner]")
    lines.append("")
    lines.append("Every figure above comes from a live API call listed in brackets — nothing is invented.")
    return {
        "token": token,
        "verdict": verdict,
        "score": score,
        "text": "\n".join(lines),
        "checks": analysis["checks"],
        "generated_at": analysis["generated_at"],
    }
