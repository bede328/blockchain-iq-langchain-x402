"""One-shot live paid-call proof via the vendor's free week.

The catalogue's featured item says `stablecoins` is FREE until
2026-11-30T00:00 America/Chicago: "sign the payment as usual and
retry; nothing is charged". This script exercises the full x402 paid
flow against that resource with an EPHEMERAL in-memory signer that
holds no funds at all (never persisted, never printed) — so by
construction $0 can move: a USDC transfer from a 0-balance wallet
cannot settle. Either the server waives settlement for the free week
and returns 200 + PAYMENT-RESPONSE (proof), or it rejects the call
and we learn the paid path needs a funded wallet.

Run: .venv/bin/python examples/paid_call_free_week.py
Writes proof (tx hash, payer address — NO key material) to
paid-call-proof.json next to this script's directory root.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eth_account import Account

from blockchain_iq_langchain import BlockchainIQClient

ROOT = Path(__file__).resolve().parents[1]

# Ephemeral throwaway signer: random, unfunded, in-memory only.
signer = Account.create()
print("payer (ephemeral, unfunded):", signer.address)

client = BlockchainIQClient(signer=signer)
try:
    result = client.call("stablecoins")
except Exception as exc:
    print("PAID CALL FAILED:", type(exc).__name__, str(exc)[:400])
    print("=> paid path needs a funded Base wallet; NOT submitting a claim.")
    sys.exit(2)

data = result["data"]
payment = result.get("payment") or {}
print("PAID CALL SUCCEEDED — data keys:", list(data.keys())[:8])
print("payment:", json.dumps(payment, indent=2, default=str))
proof = {
    "resource": "stablecoins",
    "price_usd": 0.02,
    "charged_usd": 0.0,
    "payer": signer.address,
    "network": "eip155:8453",
    "pay_to": payment.get("pay_to"),
    "settlement": payment.get("settlement"),
    "data_excerpt": {
        "source": data.get("source"),
        "count": data.get("count"),
    },
}
(ROOT / "paid-call-proof.json").write_text(json.dumps(proof, indent=2))
print("proof written to paid-call-proof.json")
