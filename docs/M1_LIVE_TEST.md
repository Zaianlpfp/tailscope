# TailScope M1 — live test report

Tested: **11 Dec 2026 ~00:45 WIB** (live, against the real CoinGecko Pro API
with the Analyst key Kinasih claimed that night). Re-run any time with:

```
COINGECKO_API_KEY=<key> .venv/bin/python tests/test_live_m1.py
```

The key is read from the environment only. It is never printed, stored in
a file, or committed — verified by grep after the run: no key string
anywhere under `tailscope/` (`.venv/` excluded).

## Results — all live shapes match the code

| Token | Verdict | Score | Notes |
|---|---|---|---|
| Wrapped SOL (blue chip) | PASS | 74/100 | After pool-age fix (was CAUTION 56 before the fix) |
| Jupiter (legit long-tail) | PASS | 74/100 | |
| BONK (meme, high volume) | PASS | 72/100 | |
| Bogus mint `1111...` | — | — | CoinGecko 404, correctly surfaced as 502 by the API |

- `token_info`, `token_pools`, `pool_ohlcv`, `simple_price` — every
  attribute the code reads (`reserve_in_usd`, `volume_usd.h24`,
  `price_change_percentage.h24`, `pool_created_at`, `fdv_usd`,
  `market_cap_usd`, 6-element OHLCV rows) exists with the expected shape.
- Full endpoint test (FastAPI TestClient, real key): `GET /health` ok,
  `POST /api/analyze` for JUP → 200 with verdict + memo, bogus mint → 502.
- Offline scoring tests: 4/4 pass (`python3 tests/test_analyze.py`).

## Bugs found live and fixed in this run

1. **Pool age was wrong (real scoring bug).** The code took the creation
   date of the *deepest* pool. For wSOL the deepest pool was created
   8 Dec 2026 (1.9 days old), so a blue chip scored "brand new" and
   landed CAUTION 56/100. Fixed: pool age now uses the *oldest* pool
   among those returned (`_oldest_pool_created` in `main.py`).
   wSOL now PASS 74/100.
2. **`solana-py` is broken on install.** `requirements.txt` asked for
   `solana>=0.35`, but solana-py 0.42 removed the sync `Client`
   (`solana.rpc.api` no longer exists) — the app could not even import.
   Fixed: `solana.py` rewritten as plain JSON-RPC over httpx (the three
   calls need no SDK); `solana`/`solders` dropped from requirements.
3. **Structure ratio boundary.** wSOL's market-cap/FDV ratio read 1.001,
   just above the old 1.0 cap, so it lost 5 points on rounding. Tolerance
   widened to 1.05 in `analyze.py` (offline tests still 4/4).

## Not verified live from this VM (sandbox egress blocks them)

- **Solana RPC** (`api.mainnet-beta.solana.com` POST → proxy 403
  `policy_denied`) and **Jupiter quote** (`quote-api.jup.ag` → connection
  refused by the egress proxy). These are VM network-policy blocks, not
  code bugs: `curl` to the same endpoints fails identically. The code
  already fails soft exactly as designed — holder/authority checks score
  neutral (12/25, 7/15) and the memo renders without a quote box.
  **Must re-verify on Render (deploy target) or any open network before
  the demo video is recorded.**
- Because of that, the holder-concentration and mint/freeze-authority
  checks have never run against live data yet. Their parsers are unit
  shaped only by the SPL mint layout, not by a live account.

## Caveats worth knowing

- **Pool age is a lower bound.** CoinGecko returns up to 20 pools per
  token, so "oldest pool" means oldest of those 20. For very old tokens
  the true first pool may be older; the scoring band (≥90 days = full
  marks) is unaffected.
- **wSOL's FDV/market-cap from CoinGecko reads ~$826M**, far below SOL's
  real ~$35B. That is CoinGecko's onchain number, reported as-is with
  its source cited in the memo — the code does not invent or correct it.
- **Sandbox `httpx` quirk:** this VM's `no_proxy` contains `[::1]`,
  which httpx 0.29.0 fails to parse (`Invalid port: ':1]'`) at client
  construction. `tests/test_live_m1.py` strips bracketed entries from
  `no_proxy` before importing httpx. The app itself keeps default proxy
  handling (correct on Render and a judge's machine).

## Status after M1

- M0 done (key claimed 11 Dec 00:27 WIB, skeleton built).
- **M1 done** — CoinGecko client + analyzer wired end to end and proven
  on 3 real tokens. Run `tests/test_live_m1.py` again any time to
  re-verify.
- M2 next (11–12 Dec): FastAPI + single-page UI (scaffold exists),
  wallet connect (read-only exposure), Jupiter quote box, UI screenshots
  for the README.
- Still Kinasih's job: create the public GitHub repo under @Zaianlpfp
  and push the scaffold; demo video (≤3 min); submit by 15 Dec 20:00 WIB
  (buffer before the 16 Dec 06:59 WIB cutoff).
