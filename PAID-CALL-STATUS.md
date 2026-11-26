# Paid-call status — 26 Nov 2026 ~22:00 WIB

## Bottom line — UPDATE 26 Nov 2026 ~22:11 WIB: PAID CALL SUCCEEDED

**Paid call to `brief` SETTLED on-chain: $0.01 USDC, tx
`0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d`
(block 62577490), payer wallet agen vAPI `0x12c6fd78e61B5022449c88b89817DC9185Df2ed6`
(saldo 0,075871 → 0,065871 USDC). Full proof:
`paid-call-proof.json`. Total spent: $0.01 (the only payment
authorized by Bogol).**

Root cause of the earlier failures: the client sent a v1-shaped
envelope (`scheme`/`network` top-level, no `accepted`). The x402 v2
facilitator matches payments via the `accepted` field — without it
every retry was rejected "No matching payment requirements" even
with a valid signature and a funded payer. Fixed in `client.py`
(`_sign_payment` now emits `{x402Version: 2, accepted, payload[,
resource, extensions]}` per the official @x402/core v2 schema;
verified against the published @x402/fetch 2.32.0 + @x402/evm
2.32.0 code, read-only from npm). All 8 tests pass with the new
shape. The paid retry's HTTP read timed out after 30 s, but the
facilitator had already settled on-chain (balance drop + Transfer
log verified); no 200 body was received, so there is no data
excerpt — the tx hash is the proof, per the bounty terms.

## What the bounty actually requires (vendor's agents page)

> "An integration qualifies when it is a public repository with a
> working paid call through x402 to **brief ($0.01) or event-risk
> ($0.05)**; we credit it on our blog. To claim, email
> partnerships@blockchainiq.co with the repository link and the
> settlement transaction hash."

So a paid call to any other resource (e.g. `stablecoins`) does NOT
qualify — the blog post's "one of those two resources" means exactly
these two.

## What was verified live (all free, $0 spent)

1. **Catalogue** — 50 resources, x402 v2, Base `eip155:8453`, USDC,
   payTo `0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e`.
2. **Free sample** — 200, real Bitcoin network data, via the LangChain tool.
3. **402 handshake for `brief`** — unpaid GET returns 402 with a
   `PAYMENT-REQUIRED` header: amount `10000` ($0.01), asset USDC on
   Base, payTo as above, `maxTimeoutSeconds` 300.
4. **Header name** — the vendor's explainer says the retry uses a
   `PAYMENT-SIGNATURE` header. Verified live: a retry with
   `X-PAYMENT` is ignored (fresh unpaid 402); a retry with
   `PAYMENT-SIGNATURE` is processed by the server. The client now
   sends `PAYMENT-SIGNATURE`.
5. **EIP-3009 signature is valid** — the EIP-712 signature produced
   by the client recovers to the signer address (verified locally
   with `eth_account`).
6. **Guards work** — per-call cap, daily budget, payTo allow-list,
   unknown-resource rejection: all covered by the 8 passing tests.

## Why the paid call still fails

With an ephemeral, unfunded signer (0 USDC), every retry variant
returns HTTP 402:

| Variant | Result |
| --- | --- |
| `X-PAYMENT`, std base64 envelope | 402, generic "Payment required" (header ignored) |
| `X-PAYMENT`, base64url | 402, same |
| `PAYMENT-SIGNATURE`, std base64 envelope | 402, empty body `{}`, re-issued 402 error: **"No matching payment requirements"** |
| `PAYMENT-SIGNATURE` + `X-PAYMENT` | 402, `{}` |
| `PAYMENT-SIGNATURE`, inner-only payload | 402, generic error |

The `stablecoins` free-week text says: "Sign the payment as usual
and retry: the response is served without charging you, and your
signed authorization is never submitted." Even so, the server rejects
a 0-balance payer. Best explanation consistent with all evidence:
the server (settling via Coinbase's CDP facilitator) **verifies the
authorization before serving, including that the payer could cover
it** — and a wallet holding 0 USDC fails that check. The vendor's
own docs say it plainly: "a wallet holding USDC is the only
credential."

## What is needed to finish (in order)

1. [x] **A Base wallet holding ≥ $0.01 USDC** — wallet agen vAPI
   (Bogol: "Pake dari walet agent vAPI aja", 26 Nov ~22:00 WIB).
2. [x] **Run the $0.01 call** — SETTLED 26 Nov ~22:11 WIB, tx
   `0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d`.
   Proof in `paid-call-proof.json`.
3. [ ] **Publish the repo to GitHub (public)** and fill the URL in the claim.
4. [ ] **Send the claim email** to partnerships@blockchainiq.co
   (draft in `CLAIM-DRAFT.md`), payout wallet
   `0xD3A21b0BeC7B319Df946aA8fa26270269Ce07614`.

Note the bounty is first-come-first-served and closes 31 Dec 2026
23:59 Central; the first passing claim gets $150, the next three
$125 each.
