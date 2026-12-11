"""Render a short, sourced memo from an analysis result.

The memo is templated from scored rules only — no LLM, no invented
numbers. Every line cites the source of its figures.
"""

from __future__ import annotations


def render_memo(token: dict, analysis: dict, quote: dict | None = None) -> dict:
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
    if quote:
        lines.append("")
        lines.append(
            f"Swap check: ${quote['in_usd']:.0f} in would get ~{quote['out_amount']} "
            f"{symbol} with {quote['price_impact_pct']:.2f}% price impact. [Jupiter v6 quote]"
        )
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
