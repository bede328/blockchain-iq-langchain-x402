"""Debug the paid-call retry: print the FULL 402 body + verify the
EIP-712 signature recovers to the signer. Ephemeral unfunded signer
only — $0 can move. No key material is printed."""

import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests
from eth_account import Account
from eth_account.messages import encode_typed_data

from blockchain_iq_langchain.client import (
    BASE_URL,
    CATALOG_PAY_TO_BASE,
    USDC_BASE,
    _b64json_decode,
    _select_base_accept,
)

signer = Account.create()
print("payer (ephemeral, unfunded):", signer.address)

s = requests.Session()
r1 = s.get(f"{BASE_URL}/stablecoins", timeout=30)
print("first call:", r1.status_code)
req = _b64json_decode(r1.headers["PAYMENT-REQUIRED"])
accept = _select_base_accept(req["accepts"])
print("accept amount:", accept["amount"], "| payTo:", accept["payTo"])

# Rebuild the exact signing the client does, then verify recovery.
from blockchain_iq_langchain import BlockchainIQClient

client = BlockchainIQClient(signer=signer)
header = client._sign_payment(accept)
payload = json.loads(base64.b64decode(header))
auth = payload["payload"]["authorization"]
print("X-PAYMENT envelope keys:", sorted(payload.keys()))
print("auth:", {k: (v[:20] + "..." if isinstance(v, str) and len(v) > 20 else v) for k, v in auth.items()})

domain = {"name": "USD Coin", "version": "2", "chainId": 8453, "verifyingContract": USDC_BASE}
types = {"TransferWithAuthorization": [
    {"name": "from", "type": "address"},
    {"name": "to", "type": "address"},
    {"name": "value", "type": "uint256"},
    {"name": "validAfter", "type": "uint256"},
    {"name": "validBefore", "type": "uint256"},
    {"name": "nonce", "type": "bytes32"},
]}
msg = {"from": auth["from"], "to": auth["to"], "value": int(auth["value"]),
       "validAfter": int(auth["validAfter"]), "validBefore": int(auth["validBefore"]),
       "nonce": bytes.fromhex(auth["nonce"][2:])}
signable = encode_typed_data(domain_data=domain, message_types=types, message_data=msg)
recovered = Account.recover_message(signable, signature=bytes.fromhex(payload["payload"]["signature"][2:]))
print("signature recovers to signer:", recovered.lower() == signer.address.lower(), "| recovered:", recovered)

r2 = s.get(f"{BASE_URL}/stablecoins", timeout=30, headers={"X-PAYMENT": header})
print("\nretry status:", r2.status_code)
print("retry body (full):")
print(r2.text[:3000])
if "PAYMENT-REQUIRED" in r2.headers:
    req2 = _b64json_decode(r2.headers["PAYMENT-REQUIRED"])
    print("retry 402 accepts:", [(a.get("network"), a.get("amount")) for a in req2.get("accepts", [])])
    print("retry 402 error field:", req2.get("error"))
