# TailScope — due diligence for Solana tokens

Paste any Solana mint. Get a sourced verdict in 30 seconds.

TailScope is an agent that does real due-diligence work on Solana's long
tail: it fetches live market, pool, holder and authority data, scores the
token on five checks, and writes a short memo in which **every figure links
to the data behind it**. Nothing is invented. Built for the Long Tail
hackathon (CoinGecko API × Superteam, AI Agents track).

## How it works

1. You paste a Solana token mint address.
2. TailScope pulls the token's pools, liquidity, volume, FDV and market cap
   from CoinGecko API (onchain), holder concentration and mint/freeze
   authority from Solana RPC, and a real buy quote from Jupiter.
3. It scores five checks (liquidity & volume, holder concentration, pool
   age & price history, market structure, authorities) and returns a
   verdict: **PASS / CAUTION / AVOID**, with a memo that cites the source
   of every number.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env        # put your CoinGecko API key in COINGECKO_API_KEY
uvicorn backend.app.main:app --reload --port 8000
```

Open http://localhost:8000 — the single-page UI is served by the API.

Run the (offline) scoring tests — no API key needed:

```bash
python3 tests/test_analyze.py
```

## How CoinGecko API is used

CoinGecko API is the core data source; the product does not work without it.

- `GET /onchain/networks/solana/tokens/{address}` — token name, symbol,
  market cap, FDV (market-structure check).
- `GET /onchain/networks/solana/tokens/{address}/pools` — pools, liquidity
  (`reserve_in_usd`), 24h volume, 24h price change (liquidity check).
- `GET /onchain/networks/solana/pools/{pool}/ohlcv/day` — price history
  (history check).
- CoinGecko data is attributed wherever it is shown, per the
  [attribution guide](https://brand.coingecko.com/).

## How Solana is used

- **Onchain data:** holder concentration via Solana RPC
  `getTokenLargestAccounts`; mint/freeze authority by parsing the SPL mint
  account (`getAccountInfo`).
- **Wallets:** connect a Solana wallet (or paste an address) and the agent
  shows your exposure to the token — read-only, nothing is signed for the
  check itself.
- **Payments/quotes:** a Jupiter v6 quote shows what a $100 buy would
  actually get, including price impact.
- **Actions/Blinks (stretch):** `GET /api/blink/{mint}` exposes the check
  as a Solana Action so it runs from any link.

## Project status

Scaffold for the Long Tail hackathon (build window 1–15 Dec 2026).
See [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) for milestones. No API keys
are committed; see `.env.example`.

## License

MIT.
