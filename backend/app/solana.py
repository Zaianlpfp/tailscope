"""Solana RPC reads used by TailScope.

Holder concentration comes from getTokenLargestAccounts (no extra API key),
and mint/freeze authority from parsing the 82-byte SPL mint account:

  mint_authority: COption<Pubkey>  (36 bytes: 4-byte tag + 32-byte pubkey)
  supply:         u64              (8 bytes)
  decimals:       u8               (1 byte)
  is_initialized: u8               (1 byte)
  freeze_authority: COption<Pubkey> (36 bytes)
  total: 82 bytes

Implemented as plain JSON-RPC over httpx on purpose: solana-py dropped
its sync Client in 0.35+ (``solana.rpc.api`` no longer exists), and these
three calls do not need the SDK. Account data comes back base64-encoded;
only the presence of each authority is needed, so no base58 decoding.
"""

from __future__ import annotations

import base64
import os
import struct

import httpx

MINT_LAYOUT_SIZE = 82


def get_rpc_url() -> str:
    return os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")


class _Rpc:
    def __init__(self, url: str | None = None):
        self.url = url or get_rpc_url()
        self._client = httpx.Client(timeout=30.0)
        self._seq = 0

    def call(self, method: str, params: list) -> dict:
        self._seq += 1
        resp = self._client.post(self.url, json={
            "jsonrpc": "2.0", "id": self._seq, "method": method, "params": params,
        })
        resp.raise_for_status()
        data = resp.json()
        if "error" in data:
            raise ValueError(f"Solana RPC {method} failed: {data['error']}")
        return data["result"]


def top10_pct(mint: str, rpc: _Rpc | None = None) -> float | None:
    """Share of total supply held by the 10 largest accounts, in percent."""
    rpc = rpc or _Rpc()
    supply = rpc.call("getTokenSupply", [mint])["value"]
    total = float(supply["amount"]) / (10 ** int(supply["decimals"]))
    if total <= 0:
        return None
    largest = rpc.call("getTokenLargestAccounts", [mint])["value"]
    top10 = sum(float(a["amount"]) / (10 ** int(a["decimals"])) for a in largest[:10])
    return top10 / total * 100.0


def _coption_present(data: bytes, offset: int) -> bool:
    """True if a COption<Pubkey> at `offset` holds a pubkey (tag == 1)."""
    (tag,) = struct.unpack_from("<I", data, offset)
    return tag != 0


def mint_authorities(mint: str, rpc: _Rpc | None = None) -> dict:
    """Return {'mint_authority': bool|None, 'freeze_authority': bool|None}.

    True = authority still live, False = renounced (None in the account),
    None = could not read the account.
    """
    rpc = rpc or _Rpc()
    result = rpc.call("getAccountInfo", [mint, {"encoding": "base64"}])["value"]
    if result is None:
        return {"mint_authority": None, "freeze_authority": None}
    raw = result["data"][0]
    data = base64.b64decode(raw)
    if len(data) < MINT_LAYOUT_SIZE:
        return {"mint_authority": None, "freeze_authority": None}
    # supply u64 at 36, decimals u8 at 44, is_initialized u8 at 45.
    return {
        "mint_authority": _coption_present(data, 0),
        "freeze_authority": _coption_present(data, 46),
    }


def wallet_balance(wallet: str, mint: str, rpc: _Rpc | None = None) -> dict | None:
    """Read-only exposure: how much of `mint` a wallet holds.

    Uses getTokenAccountsByOwner filtered by mint. Returns
    {'amount': float, 'accounts': int} or None if unreadable.
    """
    rpc = rpc or _Rpc()
    result = rpc.call("getTokenAccountsByOwner", [
        wallet, {"mint": mint}, {"encoding": "jsonParsed"},
    ])
    total = 0.0
    accounts = result.get("value", [])
    for acc in accounts:
        info = acc.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
        ui = info.get("tokenAmount", {}).get("uiAmount")
        if ui is not None:
            total += float(ui)
    return {"amount": total, "accounts": len(accounts)}
