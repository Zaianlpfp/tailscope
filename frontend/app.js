const form = document.getElementById("form");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const mint = document.getElementById("mint").value.trim();
  const wallet = document.getElementById("wallet").value.trim();
  statusEl.textContent = "Fetching live data…";
  resultEl.hidden = true;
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
    verdictEl.className = data.memo.verdict.toLowerCase();
    document.getElementById("score").textContent = `${data.memo.score}/100`;
    document.getElementById("memo").textContent = data.memo.text;
    // Rows are built from our own API's data; escape before inserting (M2 polish).
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    document.getElementById("checks").innerHTML = data.memo.checks.map((c) =>
      `<tr><td>${esc(c.name)}</td><td>${c.score}/${c.max}</td>` +
      `<td>${esc(c.detail)}<br><small>${esc(c.source)}</small></td></tr>`
    ).join("");
    resultEl.hidden = false;
    statusEl.textContent = "";
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  }
});
