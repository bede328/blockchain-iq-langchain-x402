"""Minimal x402 v2 client for the Blockchain IQ pay-per-call API.

No account, no API key. Flow (per https://www.blockchainiq.co/agents):

1. GET a resource. Free resources return 200 with JSON.
2. Paid resources return HTTP 402 with a base64 JSON ``PAYMENT-REQUIRED``
   header: x402 v2, scheme ``exact``, network ``eip155:8453`` (Base),
   amount in USDC atomic units (6 decimals), ``payTo`` address.
3. The caller signs an EIP-3009 ``transferWithAuthorization`` (USDC, Base)
   and retries the same GET with a ``PAYMENT-SIGNATURE`` header (base64
   JSON) — the header name the vendor's own docs specify
   (https://www.blockchainiq.co/blog/pay-per-call-crypto-data-x402,
   step 3). ``X-PAYMENT`` is IGNORED by this server (verified live:
   a retry with ``X-PAYMENT`` is answered with a fresh unpaid 402,
   while ``PAYMENT-SIGNATURE`` is processed).
4. On success the server answers 200 and a ``PAYMENT-RESPONSE`` header
   carries the settlement proof (transaction hash).

This module NEVER creates a wallet and NEVER holds a private key. Payment
only happens when the caller explicitly passes a signer (an
``eth_account.Account`` object). Without a signer, paid calls stop at the
402 and return the payment terms instead of paying.
"""

from __future__ import annotations

import base64
import json
import secrets
import time
from typing import Any, Optional

import requests

BASE_URL = "https://www.blockchainiq.co/api/x402/v1"
NETWORK_BASE = "eip155:8453"
BASE_CHAIN_ID = 8453
USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"  # USDC on Base
USDC_DECIMALS = 6
# payTo from the live catalogue (paymentRails[0]); calls are only ever
# paid to this address. Anything else is refused.
CATALOG_PAY_TO_BASE = "0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e"

# Resources that are free (price "free" in the catalogue). Kept as a
# fallback; the live catalogue is the source of truth.
FREE_RESOURCE_IDS = {
    "catalog",
    "sample",
    "free-dashboards",
    "free-dashboard",
    "reports-index",
    "research-index",
    "dispatch-index",
}


class BlockchainIQError(Exception):
    """Base error for this client."""


class PaymentRequired(BlockchainIQError):
    """Raised (or returned as info) when a resource needs an x402 payment.

    Attributes:
        resource_id: catalogue id that was requested.
        amount_usd: price of the call in USDC.
        amount_atomic: price in USDC atomic units (6 decimals).
        pay_to: address the payment must go to.
        asset: token contract the payment must use.
        network: CAIP-2 network, e.g. ``eip155:8453``.
        accepts: the raw ``accepts`` list from the 402 header.
    """

    def __init__(self, resource_id: str, accept: dict, accepts: list):
        self.resource_id = resource_id
        self.amount_atomic = int(accept["amount"])
        self.amount_usd = self.amount_atomic / 10**USDC_DECIMALS
        self.pay_to = accept["payTo"]
        self.asset = accept["asset"]
        self.network = accept["network"]
        self.accepts = accepts
        super().__init__(
            f"Payment required for '{resource_id}': "
            f"${self.amount_usd:.2f} USDC on {self.network} "
            f"to {self.pay_to}. No signer configured, so nothing was paid."
        )

    def as_dict(self) -> dict:
        return {
            "status": "payment_required",
            "resource": self.resource_id,
            "amount_usd": self.amount_usd,
            "amount_atomic": self.amount_atomic,
            "asset": self.asset,
            "network": self.network,
            "pay_to": self.pay_to,
            "hint": (
                "Pass a signer (eth_account Account with a small USDC "
                "balance on Base) to BlockchainIQClient to pay, or call a "
                "free resource such as 'sample'."
            ),
        }


def _b64json_decode(raw: str) -> dict:
    raw = raw.strip()
    # Standard base64 (the server's header decodes with it); tolerate
    # missing padding.
    raw += "=" * (-len(raw) % 4)
    return json.loads(base64.b64decode(raw))


def _b64json_encode(obj: dict) -> str:
    return base64.b64encode(json.dumps(obj).encode()).decode()


def _select_base_accept(accepts: list) -> dict:
    """Pick the Base (EVM) payment option and validate it.

    Refuses anything that is not exactly: scheme ``exact``, network
    ``eip155:8453``, asset USDC-on-Base, payTo the catalogue address.
    """
    for accept in accepts:
        if accept.get("network") != NETWORK_BASE:
            continue
        if accept.get("scheme") != "exact":
            raise BlockchainIQError(
                f"Unsupported x402 scheme: {accept.get('scheme')!r}"
            )
        if accept.get("asset", "").lower() != USDC_BASE.lower():
            raise BlockchainIQError(
                f"Unexpected payment asset: {accept.get('asset')!r} "
                f"(expected USDC on Base {USDC_BASE})"
            )
        if accept.get("payTo", "").lower() != CATALOG_PAY_TO_BASE.lower():
            raise BlockchainIQError(
                f"Unexpected payTo: {accept.get('payTo')!r} "
                f"(expected catalogue payTo {CATALOG_PAY_TO_BASE})"
            )
        return accept
    raise BlockchainIQError(
        f"No Base ({NETWORK_BASE}) payment option in 402 response; "
        "Solana payments are not implemented by this client."
    )


class BlockchainIQClient:
    """Thin client for the Blockchain IQ x402 API.

    Args:
        max_usdc_per_call: hard cap per paid call (default $0.10; the
            vendor's own guide says cap at $2.00 or less). A 402 above
            this is refused, never signed.
        daily_budget_usd: hard cap on total paid calls per client
            instance per day (default $1.00).
        signer: optional ``eth_account.Account`` used to sign EIP-3009
            authorizations. If None, paid calls stop at the 402.
        base_url: API base URL (default the live catalogue root).
        session: optional ``requests.Session``.
    """

    def __init__(
        self,
        max_usdc_per_call: float = 0.10,
        daily_budget_usd: float = 1.00,
        signer: Any = None,
        base_url: str = BASE_URL,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.max_usdc_per_call = max_usdc_per_call
        self.daily_budget_usd = daily_budget_usd
        self.signer = signer
        self.session = session or requests.Session()
        self._catalog: Optional[dict] = None
        self.spent_today_usd = 0.0
        self.last_payment: Optional[dict] = None

    # -- catalogue ----------------------------------------------------

    def get_catalog(self) -> dict:
        if self._catalog is None:
            resp = self.session.get(self.base_url, timeout=30)
            resp.raise_for_status()
            self._catalog = resp.json()
        return self._catalog

    def list_resources(self) -> list[dict]:
        """[ {id, path, price, title, description} ] for every resource."""
        catalog = self.get_catalog()
        out = []
        for item in catalog.get("data", []):
            out.append(
                {
                    "id": item.get("id"),
                    "method": item.get("method"),
                    "path": item.get("path"),
                    "price": item.get("price"),
                    "title": item.get("title"),
                    "description": item.get("description"),
                }
            )
        return out

    def _resolve_path(self, resource_id: str, params: dict) -> str:
        """Turn a catalogue id + params into a concrete API path."""
        for item in self.get_catalog().get("data", []):
            if item.get("id") == resource_id:
                path = item["path"]
                break
        else:
            known = [i.get("id") for i in self.get_catalog().get("data", [])]
            raise BlockchainIQError(
                f"Unknown resource {resource_id!r}. Known ids: "
                + ", ".join(sorted(known))
            )
        # Fill {path} params, the rest become a query string.
        params = dict(params or {})
        for key in list(params):
            token = "{" + key + "}"
            if token in path:
                path = path.replace(token, str(params.pop(key)))
        if "{" in path and "}" in path:
            raise BlockchainIQError(
                f"Missing path parameter for {resource_id}: {path} "
                f"(got params {sorted(params)})"
            )
        return path, params

    # -- calls --------------------------------------------------------

    def call(self, resource_id: str, params: Optional[dict] = None) -> dict:
        """Call one resource.

        Returns ``{"data": <parsed JSON>, "payment": <settlement|None>}``.
        Free resources return ``payment=None``. For a paid resource with
        no signer configured, raises :class:`PaymentRequired` (nothing
        is paid). With a signer, pays (subject to the caps) and retries.
        """
        path, query = self._resolve_path(resource_id, params or {})
        url = self.base_url + path[len("/api/x402/v1"):] if path.startswith("/api/x402/v1") else self.base_url + path
        resp = self.session.get(url, params=query or None, timeout=30)
        if resp.status_code == 200:
            return {"data": resp.json(), "payment": None}
        if resp.status_code != 402:
            raise BlockchainIQError(
                f"{resource_id}: HTTP {resp.status_code}: "
                f"{resp.text[:300]}"
            )
        return self._handle_402(resource_id, url, query, resp)

    def _handle_402(
        self, resource_id: str, url: str, query: dict, resp: requests.Response
    ) -> dict:
        header = resp.headers.get("PAYMENT-REQUIRED") or resp.headers.get(
            "Payment-Required"
        )
        if not header:
            raise BlockchainIQError(
                f"{resource_id}: HTTP 402 without a PAYMENT-REQUIRED header"
            )
        required = _b64json_decode(header)
        accept = _select_base_accept(required.get("accepts", []))
        amount_usd = int(accept["amount"]) / 10**USDC_DECIMALS

        # Spending safeguards — checked BEFORE any signing.
        if amount_usd > self.max_usdc_per_call:
            raise BlockchainIQError(
                f"{resource_id}: price ${amount_usd:.2f} exceeds the "
                f"per-call cap ${self.max_usdc_per_call:.2f}; refusing to pay."
            )
        if self.spent_today_usd + amount_usd > self.daily_budget_usd:
            raise BlockchainIQError(
                f"{resource_id}: price ${amount_usd:.2f} would exceed the "
                f"daily budget ${self.daily_budget_usd:.2f} "
                f"(already spent ${self.spent_today_usd:.2f}); refusing."
            )
        if self.signer is None:
            raise PaymentRequired(resource_id, accept, required["accepts"])

        payment_header = self._sign_payment(accept, required)
        retry = self.session.get(
            url, params=query or None, timeout=30,
            headers={"PAYMENT-SIGNATURE": payment_header},
        )
        if retry.status_code != 200:
            raise BlockchainIQError(
                f"{resource_id}: paid retry returned HTTP "
                f"{retry.status_code}: {retry.text[:300]}"
            )
        settlement = self._parse_payment_response(retry)
        self.spent_today_usd += amount_usd
        self.last_payment = {
            "resource": resource_id,
            "amount_usd": amount_usd,
            "network": NETWORK_BASE,
            "pay_to": accept["payTo"],
            "settlement": settlement,
        }
        return {"data": retry.json(), "payment": self.last_payment}

    def _sign_payment(self, accept: dict, required: Optional[dict] = None) -> str:
        """Build + sign the EIP-3009 authorization, return the
        PAYMENT-SIGNATURE header value.

        The header is the x402 v2 payment payload (base64 JSON). Per the
        official @x402/core v2 schema (PaymentPayloadV2Schema), the
        envelope MUST carry ``accepted`` — the selected payment
        requirement, verbatim from the 402 — plus ``resource`` and
        ``extensions`` when the 402 carries them. The facilitator
        matches the payment against the advertised requirements via
        ``accepted``; a payload without it is rejected with "No matching
        payment requirements" (verified live 26 Nov 2026: our first
        v1-shaped envelope, with top-level ``scheme``/``network`` and no
        ``accepted``, was rejected exactly that way even though the
        signature itself was valid and the payer was funded). The
        top-level ``scheme``/``network`` fields belong to the v1
        envelope and MUST NOT be sent for v2.

        Follows the x402 v2 ``exact`` scheme for EVM: EIP-712
        ``transferWithAuthorization`` on the USDC contract, then a
        base64 JSON ``{x402Version, accepted, payload[, resource,
        extensions]}`` header.
        """
        from eth_account import Account  # lazy: only needed when paying
        from eth_account.messages import encode_typed_data

        valid_before = int(time.time()) + int(
            accept.get("maxTimeoutSeconds", 300)
        )
        nonce = secrets.token_bytes(32)
        payer = self.signer.address
        domain = {
            "name": accept.get("extra", {}).get("name", "USD Coin"),
            "version": accept.get("extra", {}).get("version", "2"),
            "chainId": BASE_CHAIN_ID,
            "verifyingContract": accept["asset"],
        }
        message_types = {
            "TransferWithAuthorization": [
                {"name": "from", "type": "address"},
                {"name": "to", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "validAfter", "type": "uint256"},
                {"name": "validBefore", "type": "uint256"},
                {"name": "nonce", "type": "bytes32"},
            ]
        }
        message = {
            "from": payer,
            "to": accept["payTo"],
            "value": int(accept["amount"]),
            "validAfter": 0,
            "validBefore": valid_before,
            "nonce": nonce,
        }
        signable = encode_typed_data(
            domain_data=domain,
            message_types=message_types,
            message_data=message,
        )
        signed = Account.sign_message(signable, private_key=self.signer.key)
        payload = {
            "x402Version": 2,
            "accepted": accept,
            "payload": {
                "signature": "0x" + signed.signature.hex(),
                "authorization": {
                    "from": payer,
                    "to": accept["payTo"],
                    "value": str(accept["amount"]),
                    "validAfter": "0",
                    "validBefore": str(valid_before),
                    "nonce": "0x" + nonce.hex(),
                },
            },
        }
        if required is not None:
            if required.get("resource") is not None:
                payload["resource"] = required["resource"]
            if required.get("extensions") is not None:
                payload["extensions"] = required["extensions"]
        return _b64json_encode(payload)

    @staticmethod
    def _parse_payment_response(resp: requests.Response) -> dict:
        """Decode the PAYMENT-RESPONSE header (settlement proof)."""
        raw = resp.headers.get("PAYMENT-RESPONSE") or resp.headers.get(
            "X-PAYMENT-RESPONSE"
        )
        if not raw:
            return {"note": "no PAYMENT-RESPONSE header returned"}
        try:
            data = _b64json_decode(raw)
        except Exception:
            return {"raw": raw[:500]}
        tx_hash = (
            data.get("transaction")
            or data.get("transactionHash")
            or data.get("txHash")
            or (data.get("payload") or {}).get("transaction")
        )
        out = {"decoded": data}
        if tx_hash:
            out["transaction"] = tx_hash
        return out
