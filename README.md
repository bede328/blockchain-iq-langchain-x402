# Blockchain IQ — LangChain tools (x402)

LangChain tools for the [Blockchain IQ](https://www.blockchainiq.co) x402
pay-per-call crypto data API. No account, no API key: an unpaid request
returns HTTP 402 with the price, the agent pays in USDC on Base via the
open [x402](https://www.x402.org) standard, and gets JSON back.

Built for the Blockchain IQ x402 build bounty
(https://www.blockchainiq.co/blog/x402-build-bounties — LangChain: "A tool").
Round closes 31 Dec 2026 23:59 Central; first passing claim $150 USDC,
next three $125 each, paid in USDC on Base.

## Tools

| Tool | What it does |
| --- | --- |
| `blockchain_iq_catalog` | List all ~50 resources with price + description (free). Call first. |
| `blockchain_iq` | Call one resource by id + optional params. Returns JSON data. |

Free resources (`sample`, `catalog`, `free-dashboards`, `reports-index`,
`research-index`, `dispatch-index`) return data immediately. Paid
resources ($0.01–$19) return their x402 payment terms when no signer is
configured — nothing is ever paid silently.

## Install

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
# or: .venv/bin/pip install -r requirements.txt
```

Requires Python 3.10+, `langchain-core`, `requests`, `eth-account`.

## Use

```python
from blockchain_iq_langchain import create_blockchain_iq_tools

catalog_tool, tool = create_blockchain_iq_tools()

print(catalog_tool.invoke({}))                       # list resources
print(tool.invoke({"resource": "sample"}))           # free: BTC network data
print(tool.invoke({"resource": "brief"}))            # $0.01: payment terms (no signer -> no payment)
print(tool.invoke({"resource": "dashboard",
                   "params": {"slug": "bitcoin-network"}}))  # $0.25
```

With an agent (e.g. `create_react_agent` from `langchain`):

```python
tools = create_blockchain_iq_tools()
agent = create_react_agent(model, tools)
agent.invoke({"messages": [("user", "Get the latest crypto market brief")]})
```

## Paid calls (opt-in, capped)

Paid calls need a signer: an `eth_account` Account holding a small USDC
balance on Base. Pass it explicitly, or set `BLOCKCHAIN_IQ_PRIVATE_KEY`
(a dedicated low-balance wallet only — never a main wallet).

```python
from eth_account import Account
from blockchain_iq_langchain import create_blockchain_iq_tools

signer = Account.from_key("0x...")  # dedicated wallet, small balance
_, tool = create_blockchain_iq_tools(signer=signer)
print(tool.invoke({"resource": "brief"}))  # pays $0.01, returns data + tx hash
```

Spending safeguards (checked before any signing):

- **Per-call cap** `$0.10` by default (vendor guide: cap at $2.00 or less).
- **Daily budget** `$1.00` by default per client instance.
- **payTo allow-list**: payment is refused unless `payTo` is exactly the
  address published in the live catalogue
  (`0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e`).
- **Asset + network pinned**: USDC on Base (`eip155:8453`) only; the
  Solana payment option in the 402 is not implemented.
- **No signer = no payment**, ever: a paid call without a signer returns
  the 402 terms as data.

How payment works (x402 v2 `exact` scheme, EVM): the client reads the
`PAYMENT-REQUIRED` header, builds an EIP-3009
`transferWithAuthorization` (USDC contract on Base, 6 decimals), signs
it with EIP-712, and retries with a base64 `PAYMENT-SIGNATURE` header
(the header name the vendor's docs specify — `X-PAYMENT` is ignored by
this server). The server settles and returns the transaction hash in
`PAYMENT-RESPONSE`.

## Test

```bash
.venv/bin/python -m pytest tests/ -v
# or without pytest: .venv/bin/python tests/test_tool.py
.venv/bin/python examples/demo_free.py   # free demo, $0 spent
```

Live tests only touch free endpoints (catalog, sample) plus the unpaid
402 handshake for `brief`. No payment is attempted: the tested client
has no signer, and the signing unit test uses an ephemeral in-memory
key that is never funded, persisted, or printed.

**Known untested step (26 Nov 2026):** the live paid call itself has
not succeeded yet. The bounty only accepts a paid call to **`brief`
($0.01) or `event-risk` ($0.05)** — no other resource qualifies, and
the `stablecoins` free week does not count. A paid call needs a Base
wallet holding at least $0.01 USDC: the vendor verifies the
authorization before serving (their docs: "a wallet holding USDC is
the only credential"), and our live tests with an unfunded ephemeral
wallet were answered with HTTP 402 ("No matching payment
requirements") even though the EIP-712 signature itself is valid
(it recovers to the signer). Until that one $0.01 call is run from a
funded wallet and its `PAYMENT-RESPONSE` transaction hash recorded,
treat the paid path as implemented-per-spec but not yet proven
end-to-end. See `CLAIM-DRAFT.md` and `PAID-CALL-STATUS.md`.

## Claim

See [`CLAIM-DRAFT.md`](CLAIM-DRAFT.md) — draft claim email to
`partnerships@blockchainiq.co` (repo URL + payout wallet + proof of
paid call). Do not send until the paid-call proof exists.

## Notes

- Data is market data and analysis, not investment advice
  (https://www.blockchainiq.co/terms).
- A 404 / error response is never charged (vendor statement).
- `stablecoins` was the featured free-until-2026-11-30 resource
  ("sign the payment as usual and retry; nothing is charged") — but a
  paid call to it does **not** qualify for the bounty (only `brief` or
  `event-risk` do), and the server still rejects the call from a
  wallet holding 0 USDC.
