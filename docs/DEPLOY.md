# Deploy checklist — Kinasih's clicks (nothing here is done yet)

Deadline: submit by 15 Dec 2026 20:00 WIB (buffer; cutoff 16 Dec 06:59 WIB).

1. **Approve push** — tell Tat "push" and the local commits go to
   github.com/Zaianlpfp/tailscope. (Held per "jangan asal upload".)
2. **Render** — render.com → New → Blueprint → pick the tailscope repo.
   `render.yaml` fills everything except the secret.
3. **Set env** — in the Render dashboard, set `COINGECKO_API_KEY` to your
   Analyst key (from your email). Never paste it in chat or commit it.
4. **Verify live** — open the Render URL, run Wrapped SOL + Jupiter +
   BONK. Confirm: verdicts render, comparables line appears, exit-check
   round-trip appears, wallet exposure works. This is the first real test
   of Solana RPC + Jupiter + megafilter (blocked from Tat's VM).
5. **Screenshots** — capture the 4 shots in `docs/screenshots/README.md`,
   send them to Tat to wire into the README.
6. **Demo video ≤3 min** — screen-record: problem (30s), three tokens /
   three verdicts (90s), comparables + exit check + cited memo (30s),
   close (15s). Publish unlisted/public link.
7. **Submit** — Superteam Earn AI Agents listing from @horniboi: live URL,
   repo link, video link. Only on your explicit go.
