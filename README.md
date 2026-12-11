# TailScope — due diligence for Solana tokens

Paste any Solana mint. Get a sourced PASS / CAUTION / AVOID memo in
~30 seconds — every figure cites the endpoint it came from.

TailScope is an agent that does real due-diligence work on Solana's long
tail. It fetches live market, pool, holder and authority data, scores the
token on five checks, places it against comparable pools in the same FDV
band, proves you can actually exit with a live Jupiter round-trip quote,
shows your own wallet exposure, and writes a short memo in which
**every number links to the data behind it**. Nothing is invented, and
unknowns are labelled unknown — never silently treated as a pass.

Built for the Long Tail hackathon (CoinGecko API × Superteam, AI Agents
track). No LLM by design: the memo is generated from scored rules, so
every figure is traceable to a live API call.

## How it works

1. Paste a Solana token mint (or tap an example: Wrapped SOL / Jupiter / BONK).
2. TailScope pulls pools, liquidity, volume, FDV, security flags and holder
   distribution from CoinGecko API (onchain), cross-checks holder
   concentration and mint/freeze authority against raw Solana RPC, fetches
   peer pools via megafilter, and quotes a $100 buy **and sell-back** on
   Jupiter.
3. Five checks are scored 0–100: liquidity & volume (25), holder
   concentration incl. developer holding (25), pool age & price history
   incl. 30-day drawdown (20), market structure (15), mint/freeze
   authority & honeypot flag (15). Verdict: **PASS ≥70, CAUTION 40–69,
   AVOID <40**.
4. Optionally connect Phantom (read-only) or paste a wallet to see your
   exposure in tokens, USD, and % of supply.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env        # put your CoinGecko API key in COINGECKO_API_KEY
set -a; source .env; set +a
uvicorn backend.app.main:app --reload --port 8000
```

Open http://localhost:8000 — the single-page UI is served by the API.

Tests (no API key, no network):

```bash
python3 tests/test_analyze.py        # offline scoring core
.venv/bin/python tests/test_api_mock.py   # full API flow, mocked upstreams
```

Deploy: `render.yaml` is a Render Blueprint — create it, then set
`COINGECKO_API_KEY` in the Render dashboard. See `docs/DEPLOY.md`.

## Screenshots

<!-- TODO after deploy: link the 4 real captures from docs/screenshots/
     (verdict, cited memo, wallet exposure, caution/avoid). -->

## How CoinGecko API is used

CoinGecko API is the core data source; the product does not work without
it. Every figure in the UI/memo is tagged with its endpoint.

| Endpoint | What it drives |
|---|---|
| `GET /onchain/networks/solana/tokens/{address}` | Name, symbol, decimals, price, FDV, market cap, supply (structure check) |
| `GET /onchain/networks/solana/tokens/{address}/pools` | Liquidity (`reserve_in_usd`), 24h volume/change, pool age from oldest pool (liquidity + history checks) |
| `GET /onchain/networks/solana/tokens/{address}/info` | GT Score (context), holder count + top-10 distribution, mint/freeze authority, honeypot flag, developer holding % (holders + authorities checks) |
| `GET /onchain/networks/solana/pools/{pool}/ohlcv/day` | 30-day max drawdown (history check) |
| `GET /onchain/pools/megafilter?networks=solana&fdv_usd_min&fdv_usd_max` | Peer pools in the same FDV band → comparables percentile (Analyst plan) |

CoinGecko data is attributed in the UI wherever it is shown, per the
[attribution guide](https://brand.coingecko.com/).

## How Solana is used

- **Onchain data, cross-checked:** holder concentration via Solana RPC
  `getTokenLargestAccounts` + `getTokenSupply`; mint/freeze authority by
  parsing the 82-byte SPL mint account (`getAccountInfo`). Where CoinGecko
  and RPC disagree, the disagreement is surfaced in the API response.
- **Wallets:** Phantom connect (`window.solana`) or manual address;
  exposure via `getTokenAccountsByOwner`. Read-only — nothing is signed.
- **Exit proof:** Jupiter v6 quotes a $100 USDC buy and the immediate
  sell-back; the round-trip loss is the sellability evidence.
- **Actions/Blinks:** `GET /api/blink/{mint}` returns Solana Action
  metadata linking to the live check. The check needs no signature, so no
  transaction is faked.

## Limitations (honest list)

- No insider/bundle cluster detection and no LP-lock verification — tools
  like RugCheck/Bubblemaps do that; TailScope does not claim to.
- Token-2022 extension risks are not parsed yet.
- Holder distribution from CoinGecko token/info is beta; pool age is a
  lower bound (oldest of up to 20 returned pools).
- Comparables need ≥3 peer pools or they are omitted, not guessed.
- Not financial advice.

## Project status

Long Tail hackathon build (1–15 Dec 2026). Research:
[docs/RESEARCH.md](docs/RESEARCH.md) · Plan:
[docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) · M1 live test:
[docs/M1_LIVE_TEST.md](docs/M1_LIVE_TEST.md). No API keys are committed;
see `.env.example`.

## License

MIT — see [LICENSE](LICENSE).
