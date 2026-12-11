# TailScope — build plan (Long Tail hackathon, AI Agents track)

## Concept (one line)

**TailScope: a token due-diligence agent for Solana's long tail.** Paste any
Solana mint; the agent fetches live data, scores five checks, and writes a
short memo with a PASS / CAUTION / AVOID verdict in which every figure cites
its source. No invented numbers.

## Why this fits the AI Agents track (judging criteria)

The track's lens is: *does it act reliably on its own, and are its answers
grounded in data?*

- **Usefulness** — every Solana trader DYORs new tokens, and the long tail
  is where both the scams and the 100x live. A 30-second sourced memo is
  something a trader would use next week, not a demo toy.
- **CoinGecko data at work** — CoinGecko API is the core: token info, pools,
  liquidity, volume, OHLCV. The memo is built from it, and each figure cites
  the endpoint it came from.
- **Execution** — the agent runs end to end from the README
  (`pip install`, `uvicorn`, open the page). The scoring core is pure
  functions with offline unit tests, so the logic is verifiable without any
  API key.
- **Solana integration** — real, not decorative: holder concentration and
  mint/freeze authority come from Solana RPC; the user can connect a wallet
  (read-only exposure check); a Jupiter quote shows what a buy actually
  gets; a Solana Action/Blink exposes the check from any link.
- **Design and demo** — one input, one verdict, one memo. The 3-minute demo
  writes itself: three tokens, three verdicts.

Deliberately **not** the Builder Kit's 24/7 market-agent recipe (a reskin of
a kit recipe is explicitly "not considered for prizes"). TailScope is an
on-demand verdict agent, a different product.

No LLM dependency by design: the memo is generated from scored rules, so
every number is traceable. (Kinasih's OpenAI balance is $0, so a paid LLM
was never an option; the rule-based memo turns that into a strength.)

## Tech stack

- **Backend:** Python 3.11+ / FastAPI (Kinasih's strongest language).
  `httpx` for CoinGecko + Jupiter + Solana JSON-RPC reads (no solana-py:
  it dropped its sync client in 0.35+, verified 11 Dec during M1).
- **Frontend:** one static page (HTML/JS, no build step) served by FastAPI.
  Wallet connect via `window.solana` (Phantom) if present, else manual
  address entry.
- **Data:** CoinGecko Pro API (free Analyst key, base
  `https://pro-api.coingecko.com/api/v3`, header `x-cg-pro-api-key`),
  Solana RPC (`getTokenLargestAccounts`, `getAccountInfo`,
  `getTokenSupply`), Jupiter v6 quote (free, no key).
- **Deploy:** Render free tier (or Railway free tier) for the live demo
  link. No money spent anywhere.
- **Tests:** offline unit tests for the scoring core
  (`python3 tests/test_analyze.py`).

## Repo layout

```
tailscope/
  README.md                 # setup, "How CoinGecko API is used", "How Solana is used"
  .env.example              # COINGECKO_API_KEY, SOLANA_RPC_URL, JUPITER_QUOTE_URL
  backend/
    requirements.txt
    app/
      main.py               # FastAPI: /health, POST /api/analyze, GET /api/blink/{mint}
      coingecko.py          # Pro API client (onchain token/pools/ohlcv, simple price)
      solana.py             # RPC: top-10 holders, mint/freeze authority parse
      analyze.py            # pure scoring: 5 checks -> 0-100 + PASS/CAUTION/AVOID
      memo.py               # templated memo rendering (every figure cites its source)
      jupiter.py            # Jupiter v6 quote ($100 buy -> out amount + price impact)
  frontend/
    index.html  app.js  styles.css   # single-page UI
  tests/
    test_analyze.py         # offline scoring tests (no key, no network)
  docs/
    BUILD_PLAN.md           # this file
```

## Milestones (WIB; deadline 16 Dec 2026 06:59 WIB)

- **M0 — 11 Dec (today, ~1 h):** Kinasih claims the Analyst API key
  (deadline 13 Dec 06:59 WIB — do it TODAY, it is emailed to him) and
  creates the public GitHub repo. Scaffold (this directory) is done.
  **DONE 11 Dec 00:27 WIB: key claimed + verified live.** Repo creation
  still Kinasih's job.
- **M1 — 11–12 Dec:** CoinGecko client + analyzer core wired end to end.
  Test with 5 known tokens: 1 blue-chip (e.g. SOL/wrapped SOL), 1 legit
  long-tail, 1 fresh pool, 1 thin-liquidity token, 1 dead/rugged token.
  Verify every endpoint shape against the live API; fix the memo wording.
  **DONE 11 Dec ~00:45 WIB — see `docs/M1_LIVE_TEST.md`.** Tested 3 real
  tokens (wSOL PASS 74, JUP PASS 74, BONK PASS 72) + bogus-mint error
  path; fixed pool-age bug, solana-py removal, ratio tolerance. Solana
  RPC + Jupiter quote unverifiable from this VM (egress policy) — re-verify
  on Render before the demo video.
- **M2 — 12–13 Dec:** FastAPI + single-page UI (paste mint -> memo with
  verdict badge + per-check table + sources). Wallet connect (read-only
  exposure) + Jupiter quote box. Screenshot the UI for the README.
- **M3 — 14 Dec:** Blink/Action endpoint (stretch; drop it if time is
  short — it is not required), README finished (setup, CoinGecko section,
  Solana section, 2–4 screenshots/GIFs), free-tier deploy (Render),
  clean-machine test: clone -> pip install -> run, exactly as a judge
  would.
- **M4 — 15 Dec (submit by 20:00 WIB, buffer before the 23:59 UTC /
  16 Dec 06:59 WIB cutoff):** demo video <= 3 min (screen recording:
  three tokens, three verdicts, narrate the sources), final QA, submit
  via the AI Agents listing on Superteam Earn.

## Risks / notes

- CoinGecko onchain response shapes (pool attributes, OHLCV list) must be
  verified against the live API in M1; the skeleton uses the documented
  shapes and fails loudly (502 with the upstream error) if they differ.
- The free Analyst key is rate-limited (500 RPM, 500k calls) — plenty for
  this product; cache token info for a few minutes to be safe.
- Never commit `.env` or any API key. A leaked key disqualifies the entry.
- "One project, one track": submit TailScope to AI Agents only.
- Demo video: keep it under 3 minutes, viewable by link (YouTube/Loom/X).

## What Kinasih must do himself (agent cannot)

1. **Claim the Analyst API key — by 13 Dec 2026 06:59 WIB, ideally today
   11 Dec.** Form: https://tally.so/r/4arjxO — email, name, X handle
   (optional), Superteam Earn profile link
   (https://superteam.fun/earn/t/horniboi), GitHub URL (optional),
   country = Indonesia. The key is emailed to him. The agent must not
   claim it (it has to come from the horniboi account).
2. **Create the public GitHub repo** (under @Zaianlpfp) and push this
   scaffold when ready. Do not push yet — the task was scaffold-only.
3. **Demo video (<= 3 min)** — record the screen run (or approve an
   agent-assembled cut) and publish it as an unlisted/public link.
4. **Submit on Superteam Earn** (AI Agents listing:
   https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/)
   before 15 Dec 23:59 UTC — from the horniboi account, with repo link,
   demo video, and the README sections the listing requires.
5. **Build in public (optional but recommended):** post progress on X
   tagging @coingecko_api and @superteam.

## Verified facts (checked live 11 Dec 2026 ~00:15 WIB)

- Hackathon: https://superteam.fun/earn/hackathon/long-tail — build window
  1–15 Dec 2026; submissions close 15 Dec 23:59 UTC (= 16 Dec 06:59 WIB);
  results 22 Dec 2026; $125,000+ pool = $31,250 USDC + API plans worth
  $90,432 + 8 Seeker phones; 5 tracks x 5 winners = 25 winners.
- AI Agents track:
  https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
  Prizes (total value per place): 1st $3,000 USDC + 1-yr Lite plan
  ($5,988); 2nd $2,000 USDC + 1-yr Lite; 3rd $1,250 USDC + 1-yr Lite;
  4th/5th 1-yr Analyst plan ($1,548, no cash). USDC only for 1st–3rd.
  $6,250 USDC per track x 5 tracks = $31,250 total USDC. Confirmed live.
- Judging: Usefulness, CoinGecko data at work, Execution (judge can run it
  from the README), Solana integration, Design and demo. Lens: acts
  reliably on its own + answers grounded in data.
- API key claim: https://tally.so/r/4arjxO, by 12 Dec 23:59 UTC
  (= 13 Dec 06:59 WIB). Analyst access until 31 Dec 2026, REST +
  WebSocket, no webhooks, 500k calls / 500 RPM.
- Changes since 10 Dec: none on headline figures. (Secondary sources still
  showing $25,000 USDC / 4 tracks / 20 winners are stale launch figures;
  the Seeker track was added 4 Dec.)
- Submission needs: live app/demo link (or repo link if no UI), public
  GitHub repo, demo video <= 3 min, README with setup + .env.example +
  "How CoinGecko API is used" + "How Solana is used" + 2–4 screenshots/
  GIFs, CoinGecko attribution wherever data is shown.
