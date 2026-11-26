"""Try X-PAYMENT variants (all free: ephemeral unfunded signer, $0 can
move). Prints status + first 200 chars of body for each variant."""

import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests
from eth_account import Account

from blockchain_iq_langchain import BlockchainIQClient
from blockchain_iq_langchain.client import (
    BASE_URL,
    _b64json_decode,
    _select_base_accept,
)

signer = Account.create()
client = BlockchainIQClient(signer=signer)
s = requests.Session()
r1 = s.get(f"{BASE_URL}/stablecoins", timeout=30)
accept = _select_base_accept(_b64json_decode(r1.headers["PAYMENT-REQUIRED"])["accepts"])
std_header = client._sign_payment(accept)
payload = json.loads(base64.b64decode(std_header))
inner = payload["payload"]  # {signature, authorization} only

b64url = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
b64url_inner = base64.urlsafe_b64encode(json.dumps(inner).encode()).decode().rstrip("=")

variants = [
    ("A: X-PAYMENT std b64 (baseline)", {"X-PAYMENT": std_header}),
    ("B: X-PAYMENT b64url", {"X-PAYMENT": b64url}),
    ("C: PAYMENT-SIGNATURE std b64", {"PAYMENT-SIGNATURE": std_header}),
    ("D: X-PAYMENT + PAYMENT-SIGNATURE", {"X-PAYMENT": std_header, "PAYMENT-SIGNATURE": std_header}),
    ("E: X-PAYMENT inner-only b64url", {"X-PAYMENT": b64url_inner}),
]
for name, headers in variants:
    r = s.get(f"{BASE_URL}/stablecoins", timeout=30, headers=headers)
    print(f"{name}: HTTP {r.status_code} :: {r.text[:200]}")
