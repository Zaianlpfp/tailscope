const form = document.getElementById("form");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

document.querySelectorAll(".chip").forEach((b) =>
  b.addEventListener("click", () => {
    document.getElementById("mint").value = b.dataset.mint;
    form.requestSubmit();
  })
);

document.getElementById("connect").addEventListener("click", async () => {
  const provider = window.solana;
  if (!provider || !provider.isPhantom) {
    statusEl.textContent = "Phantom not detected — paste your wallet address instead (read-only).";
    return;
  }
  try {
    const resp = await provider.connect({ onlyIfTrusted: false });
    document.getElementById("wallet").value = resp.publicKey.toString();
    statusEl.textContent = "Wallet connected (read-only — nothing will be signed).";
  } catch {
    statusEl.textContent = "Wallet connection declined — paste an address instead.";
  }
});

const prefill = new URLSearchParams(location.search).get("mint");
if (prefill) document.getElementById("mint").value = prefill;

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const mint = document.getElementById("mint").value.trim();
  const wallet = document.getElementById("wallet").value.trim();
  statusEl.textContent = "Fetching live data from CoinGecko, Solana RPC and Jupiter…";
  resultEl.hidden = true;
  document.getElementById("run").disabled = true;
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mint, wallet: wallet || null }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Request failed (${res.status})`);
    }
    const data = await res.json();
    const verdictEl = document.getElementById("verdict");
    verdictEl.textContent = data.memo.verdict;
    verdictEl.className = "badge " + data.memo.verdict.toLowerCase();
    document.getElementById("score").textContent = `${data.memo.score}/100`;
    const t = data.memo.token || {};
    document.getElementById("tokenname").textContent = t.name ? `— ${t.name} (${t.symbol || ""})` : "";
    document.getElementById("bars").innerHTML = data.memo.checks.map((c) => {
      const pct = Math.round((c.score / c.max) * 100);
      const cls = pct >= 70 ? "good" : pct >= 40 ? "mid" : "bad";
      return `<div class="bar-row"><span>${esc(c.name)}</span><div class="bar"><div class="fill ${cls}" style="width:${pct}%"></div></div><span>${c.score}/${c.max}</span></div>`;
    }).join("");
    document.getElementById("memo").textContent = data.memo.text;
    document.getElementById("checks").innerHTML =
      "<tr><th>Check</th><th>Score</th><th>Evidence [source]</th></tr>" +
      data.memo.checks.map((c) =>
        `<tr><td>${esc(c.name)}</td><td>${c.score}/${c.max}</td>` +
        `<td>${esc(c.detail)}<br><small>${esc(c.source)}</small></td></tr>`
      ).join("");
    resultEl.hidden = false;
    statusEl.textContent = "";
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  } finally {
    document.getElementById("run").disabled = false;
  }
});

document.getElementById("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(document.getElementById("memo").textContent);
  statusEl.textContent = "Memo copied.";
});
