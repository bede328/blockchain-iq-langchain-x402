"""Tests for the Blockchain IQ LangChain tools.

Run:  .venv/bin/python -m pytest tests/ -v
(or .venv/bin/python tests/test_tool.py for a dependency-free run)

Live tests hit the real Blockchain IQ API but ONLY touch free
endpoints (catalog, sample) plus the unpaid 402 handshake for
`brief`. No payment is ever attempted: the client under test has no
signer, and the signing unit test uses an ephemeral in-memory key
that is never funded, never persisted, and never printed.
"""

import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from blockchain_iq_langchain import create_blockchain_iq_tools
from blockchain_iq_langchain.client import (
    CATALOG_PAY_TO_BASE,
    NETWORK_BASE,
    BlockchainIQClient,
    BlockchainIQError,
    PaymentRequired,
    _select_base_accept,
)

CLIENT = BlockchainIQClient()  # no signer: paid calls must stop at 402


def test_catalog_live():
    resources = CLIENT.list_resources()
    assert len(resources) >= 40, f"expected 40+ resources, got {len(resources)}"
    by_id = {r["id"]: r for r in resources}
    assert by_id["brief"]["price"] == "$0.01"
    assert by_id["sample"]["price"] == "free"
    assert by_id["catalog"]["price"] == "free"
    print(f"catalog OK: {len(resources)} resources, brief=$0.01")


def test_sample_free_via_tool():
    _, tool = create_blockchain_iq_tools(client=CLIENT)
    out = json.loads(tool.invoke({"resource": "sample"}))
    assert out["status"] == "ok", out
    assert out["data"]["data"]["chain"] == "btc"
    assert out.get("payment") is None
    print("sample via tool OK:", out["data"]["data"]["title"])


def test_brief_402_without_signer():
    """Paid call with no signer: must return the 402 terms, pay nothing."""
    _, tool = create_blockchain_iq_tools(client=CLIENT)
    out = json.loads(tool.invoke({"resource": "brief"}))
    assert out["status"] == "payment_required", out
    assert out["amount_usd"] == 0.01, out
    assert out["network"] == NETWORK_BASE
    assert out["pay_to"].lower() == CATALOG_PAY_TO_BASE.lower()
    assert CLIENT.spent_today_usd == 0.0
    assert CLIENT.last_payment is None
    print("brief 402 OK: $0.01, payTo matches catalogue, $0 spent")


def test_cap_guard_refuses_expensive_call():
    cheap_client = BlockchainIQClient(max_usdc_per_call=0.001)
    try:
        cheap_client.call("brief")
    except BlockchainIQError as exc:
        assert "exceeds the per-call cap" in str(exc), exc
        print("cap guard OK:", exc)
        return
    raise AssertionError("cap guard did not refuse the $0.01 call")


def test_unknown_resource():
    try:
        CLIENT.call("no-such-resource")
    except BlockchainIQError as exc:
        assert "Unknown resource" in str(exc), exc
        print("unknown-resource OK:", str(exc)[:80])
        return
    raise AssertionError("unknown resource was not rejected")


def test_payto_mismatch_refused():
    bad = {
        "scheme": "exact",
        "network": NETWORK_BASE,
        "amount": "10000",
        "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "payTo": "0x0000000000000000000000000000000000000000",
    }
    try:
        _select_base_accept([bad])
    except BlockchainIQError as exc:
        assert "Unexpected payTo" in str(exc), exc
        print("payTo guard OK:", exc)
        return
    raise AssertionError("wrong payTo was not refused")


def test_eip3009_signing_shape():
    """Signing produces a well-formed x402 v2 PAYMENT-SIGNATURE header
    (ephemeral key, never funded/persisted/printed — signing logic
    only). The envelope MUST carry ``accepted`` (the selected 402
    requirement, verbatim) — without it the facilitator rejects the
    payment with "No matching payment requirements" (verified live
    26 Nov 2026). Top-level ``scheme``/``network`` are v1 fields and
    must NOT be present for v2."""
    from eth_account import Account

    ephemeral = Account.create()  # in-memory throwaway, no funds
    client = BlockchainIQClient(signer=ephemeral)
    accept = {
        "scheme": "exact",
        "network": NETWORK_BASE,
        "amount": "10000",
        "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "payTo": CATALOG_PAY_TO_BASE,
        "maxTimeoutSeconds": 300,
        "extra": {"name": "USD Coin", "version": "2"},
    }
    required = {
        "resource": {"url": "https://www.blockchainiq.co/api/x402/v1/brief"},
        "extensions": {"bazaar": {"info": {}}},
        "accepts": [accept],
    }
    header = client._sign_payment(accept, required)
    payload = json.loads(base64.b64decode(header))
    assert payload["x402Version"] == 2
    assert "scheme" not in payload, payload
    assert "network" not in payload, payload
    assert payload["accepted"] == accept, payload
    assert payload["resource"] == required["resource"], payload
    assert payload["extensions"] == required["extensions"], payload
    auth = payload["payload"]["authorization"]
    assert auth["from"].lower() == ephemeral.address.lower()
    assert auth["to"].lower() == CATALOG_PAY_TO_BASE.lower()
    assert auth["value"] == "10000"
    assert auth["validAfter"] == "0"
    assert int(auth["validBefore"]) > 0
    assert len(payload["payload"]["signature"]) == 132  # 0x + 65 bytes
    print("EIP-3009 signing shape OK (from =", ephemeral.address[:10] + "...)")


def test_tool_schema():
    catalog_tool, data_tool = create_blockchain_iq_tools(client=CLIENT)
    assert catalog_tool.name == "blockchain_iq_catalog"
    assert data_tool.name == "blockchain_iq"
    schema = data_tool.args_schema.model_json_schema()
    assert "resource" in schema["properties"]
    assert "params" in schema["properties"]
    print("tool schema OK:", sorted(schema["properties"]))


if __name__ == "__main__":
    for fn in [
        test_catalog_live,
        test_sample_free_via_tool,
        test_brief_402_without_signer,
        test_cap_guard_refuses_expensive_call,
        test_unknown_resource,
        test_payto_mismatch_refused,
        test_eip3009_signing_shape,
        test_tool_schema,
    ]:
        fn()
    print("\nALL 8 TESTS PASSED (no payment made, $0 spent)")
