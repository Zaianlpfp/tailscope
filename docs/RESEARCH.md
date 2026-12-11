# TailScope research — before M2 (11 Dec 2026, ~23:40 WIB)

Kinasih's instruction: research first, then build; nothing uploaded/pushed/
deployed/submitted without his approval. This file is the basis for the M2
build decisions. Deadline: 16 Dec 2026 06:59 WIB.

## 1. What judges actually reward

Official track page (superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data):

- **Usefulness** — a real problem for a specific user; would someone use it
  next week?
- **CoinGecko data at work** — the data drives the product and is used well.
- **Execution** — works end to end; a judge can run it from the README.
- **Solana integration** — meaningful: onchain data, wallets, payments,
  programs, Actions/Blinks.
- **Design and demo** — clear UX, clear 3-minute story.
- Lens: *does it act reliably on its own, and are its answers grounded in
  data?*
- Submission: live app/demo link (or repo), public GitHub repo, demo video
  ≤3 min, README with setup + `.env.example` + "How CoinGecko API is used"
  + "How Solana is used" + 2–4 screenshots/GIFs, CoinGecko attribution.
  Leaked keys or fabricated results = out.

Critical finding: **"Token due-diligence agent" is literally idea #1 on the
track page** — ticker/address in, price history + liquidity + holder
concentration + security flags + **same-category comparables** out, memo
with every figure linked to its data. TailScope matches the prompt, which
is good for fit but means many entrants will build the same thing. Public
repos already visible in this exact niche during the build window:
`gecko-sentinel` (watchlist + alerts), `Rug-radar` (Telegram-style rug
score), `tailguard` (forensics + policy gate + devnet program),
`long-tail-agent` (brief + endpoint trail), `memesonar` (graduation
survival stats). Common patterns in the strong ones: every number tagged
with its endpoint, token/info security fields, top_holders, OHLCV drawdown,
explicit unknown handling, README endpoint table.

What wins in Superteam agent tracks generally (ASI/Imperial/Seoulana
listings): functioning end-to-end demo a judge can run, agent acting on its
own (not a form with an LLM wrapper), proof over plumbing, clear 3-minute
story (problem → demo → why trust it).

Implications for TailScope:
- The memo-with-citations is table stakes, not the differentiator.
- Differentiators we can still own before the deadline:
  1. **Comparables** (explicitly in the track prompt, absent in M1):
     "vs N Solana pools in the same FDV band, this token's liquidity/volume
     sits at the Xth percentile" — grounded, CoinGecko-only (megafilter).
  2. **Sellability round-trip**: Jupiter buy quote *and* sell-back quote —
     "can you actually exit?" is the question RugCheck-style tools answer
     with LP-lock data we don't have; a live round-trip quote is our
     honest equivalent.
  3. **Wallet exposure that actually works** (M1 accepted a wallet field
     and ignored it — a judge would catch that).
  4. **Cross-source verification**: CoinGecko token/info authority/holder
     fields checked against raw Solana RPC; disagreement is shown, not
     hidden. That is the "grounded" lens made visible.
  5. Reliability: fail-soft per source, unknown ≠ pass, offline tests,
     one-command run.

## 2. Competitors (existing products)

| Tool | What it does well | Gap TailScope can fill |
|---|---|---|
| RugCheck | Default first pass; 20+ signals, insider networks, LP locked/burned (heaviest weight), Token-2022 flags | Score is opaque-ish, no market context (volume/FDV/comparables), no memo, per-check source/time not stated |
| SolSniffer | Single 0–100 Sniff Score, 18+ indicators, beginner-friendly | Paid tiers, limited bundle detection, no market/comparable context |
| Bubblemaps | Visual holder-cluster graph, funding links | No verdict/score, no market data, premium |
| GMGN | Terminal + dev-sell tracker + smart-money cohorts | Trading terminal (1% fee), not a neutral memo; dev history is its moat |
| Birdeye | Clean analytics, holder/PnL depth | Lags on brand-new launches, premium, security panel is a checklist not a verdict |

Positioning: TailScope is **not** a rug scanner clone. It is the
*30-second sourced memo* layer: market structure + security flags +
comparables + exit quote + your own exposure, every figure cited, unknowns
labelled unknown. We will not claim insider/bundle detection or LP-lock
status we cannot verify — saying so plainly in the README is itself a
groundedness signal.

## 3. Data we can add before the deadline

CoinGecko onchain (Analyst key already claimed):
- `GET /onchain/networks/solana/tokens/{address}/info` — GT Score +
  details, holder count + distribution % (top_10/11_20/21_40/rest),
  mint/freeze authority ("yes"/"no"), `is_honeypot`,
  developer holding %, categories, launchpad details. **Highest value:
  one call strengthens holders + authorities + adds dev/honeypot flags,
  and backs up RPC when RPC is unreachable.**
- `GET /onchain/networks/solana/tokens/{address}/top_holders` — exact
  top-holder shares (Analyst+). Defensive parsing; shape not yet verified
  live from this VM.
- `GET /onchain/pools/megafilter?networks=solana&fdv_usd_min&fdv_usd_max`
  — Analyst+; peer pools in the same FDV band for comparables
  (median liquidity/volume, percentile). Fail-soft.
- Pool OHLCV (`/pools/{pool}/ohlcv/day`, client already exists, unused) —
  max drawdown + volatility for the history check; catches crashes the
  24h % hides.
- `holders_chart`, `top_traders`, pool `trades` (anomalous flags) — real,
  but lower priority than the above; skip unless time remains.

Solana RPC (raw JSON-RPC, already in place):
- `getTokenAccountsByOwner` — wallet exposure (balance, % of supply).
- Existing: `getTokenLargestAccounts`, `getAccountInfo` mint parse.
- Token-2022 extension parsing — valuable but fiddly; defer (note as
  limitation).

Jupiter v6 quote: buy quote exists; add sell-back quote of the bought
amount → round-trip cost % (sellability evidence).

## 4. Decisions for M2 (priority order)

Add/change:
1. token/info integration + cross-check vs RPC (holders, authorities,
   dev %, honeypot, GT Score shown as context, not blended into our score).
2. Wallet exposure end-to-end (manual address + Phantom connect button,
   read-only).
3. Jupiter round-trip quote with human-formatted amounts (decimals-aware).
4. Comparables via megafilter FDV band (fail-soft, display + memo line).
5. OHLCV drawdown in history check.
6. UI: verdict badge, per-check bars, sources, example-token buttons,
   copy-memo, CoinGecko attribution footer, honest "unknown" states.
7. Mock-based endpoint tests (analyze flow without network/key), parser
   tests; keep offline scoring tests.
8. `render.yaml` + deploy steps for Kinasih (he clicks + sets env),
   README final (endpoint table, limitations, screenshot placeholders),
   LICENSE file (README already claims MIT).

Drop/defer:
- Blink POST transaction flow (GET metadata + real icon only; a check
  needs no signature — do not fake one).
- LLM anything, watchlist/alerts, insider-cluster claims, Token-2022
  parsing — out of scope before deadline; listed as limitations/roadmap.

Biggest risks to submit:
1. Solana RPC + Jupiter + new CoinGecko endpoints unverified live from
   this VM (egress) — must re-verify on Render/open network before the
   demo video; code must fail soft so the demo never hard-crashes.
2. Demo video + screenshots + deploy all depend on Kinasih's clicks;
   leave him a one-page checklist with exact steps.
3. Crowded niche — demo story must lead with comparables + round-trip
   exit + cited memo, not "another rug score".

Sources: Superteam track listing; CoinGecko docs (endpoint overview,
token info, megafilter); RugCheck/SolSniffer/Bubblemaps/GMGN/Birdeye
comparison pages (rugsignal.com, canarytape.tech, uwuu.ai, memeassist.com);
public hackathon repos named above. Checked 11 Dec 2026.
