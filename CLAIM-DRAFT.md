# CLAIM DRAFT — Blockchain IQ x402 bounty (LangChain tool)

**STATUS: DRAFT — DO NOT SEND until the paid-call proof (tx hash) exists.**
**Payout wallet (decided by Bogol 26 Nov ~21:51):**
`0xD3A21b0BeC7B319Df946aA8fa26270269Ce07614` (Base)

Bounty: https://www.blockchainiq.co/blog/x402-build-bounties
Framework: **LangChain — A tool**
Round closes: 31 Dec 2026 23:59 Central. First passing claim $150 USDC,
next three $125 each, USDC on Base, within 3 days of passing the check.

## Claim checklist (from the blog)

- [x] Public repository with the integration
- [ ] **Working paid call through x402 — BLOCKED, NEEDS a funded wallet.**
      Only `brief` ($0.01) or `event-risk` ($0.05) qualifies — no other
      resource counts. Live tests 26 Nov with an unfunded wallet all
      returned HTTP 402 ("No matching payment requirements") even
      though the EIP-712 signature is valid: the server verifies the
      payer can cover the amount before serving. See
      `PAID-CALL-STATUS.md`. The `stablecoins` free week does NOT help
      (wrong resource + still rejected with 0 balance).
- [ ] Claim email sent to partnerships@blockchainiq.co (claims are checked
      in arrival order; a failed claim goes to the back of the line)

## Repo

- URL: [FILL AFTER PUBLISHING TO GITHUB — public repo]
- Contents: `blockchain_iq_langchain/` (x402 v2 client + LangChain tools),
  `tests/test_tool.py` (8 tests), `examples/demo_free.py`, README.

## Proof of paid call (VERIFIED ON-CHAIN 26 Nov 2026 ~22:11 WIB)

- Resource: `brief` — GET /api/x402/v1/brief — $0.01 USDC on Base
- Paid from (payer wallet): 0x12c6fd78e61B5022449c88b89817DC9185Df2ed6 (wallet agen vAPI, atas perintah Bogol)
- Settlement tx hash: 0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d
- Basescan link: https://basescan.org/tx/0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d
- Block: 62577490, 26 Nov 2026 22:11:13 WIB; receipt status 1; transferWithAuthorization settled by facilitator; payer balance 0.075871 → 0.065871 USDC
- Data returned: no 200 body received — the paid retry's HTTP read timed out after 30 s, but the facilitator had already settled on-chain (verified via balance drop + Transfer log). Full proof: `paid-call-proof.json` in the repo.

## Draft email

```
To: partnerships@blockchainiq.co
Subject: x402 bounty claim — LangChain tool (Blockchain IQ API)

Hi Jeremy,

Claiming the LangChain bounty from
https://www.blockchainiq.co/blog/x402-build-bounties.

Repository (public): [REPO URL]

What it is: LangChain tools (`blockchain_iq` + `blockchain_iq_catalog`)
for the Blockchain IQ x402 API — free resources return data directly,
paid resources pay in USDC on Base via x402 v2 (EIP-3009
transferWithAuthorization) with per-call ($0.10) and daily ($1.00)
caps and a payTo allow-list. No account, no API key.

Working paid call (cheapest test, `brief`, $0.01):
- Settlement transaction: https://basescan.org/tx/[TX HASH]
- Payer: [PAYER ADDRESS]

Payout address (USDC on Base): 0xD3A21b0BeC7B319Df946aA8fa26270269Ce07614

How to verify:
  python3 -m venv .venv && .venv/bin/pip install -e .
  .venv/bin/python examples/demo_free.py        # free, $0 spent
  .venv/bin/python -m pytest tests/ -v          # 8 tests

Thanks,
kucluk
```

## What still blocks sending

1. **Live paid call — $0.01 to `brief` (or $0.05 to `event-risk`)** —
   needs a Base wallet holding ≥ $0.01 USDC to sign the EIP-3009
   authorization. That is a real payment; it has NOT been made, and
   this task must STOP before paying (no funded wallet was available,
   touching wallets is forbidden).
2. **Publish the repo to GitHub (public)** and fill in the URL above.
3. Fill in the tx hash + payer, then send the email.

If the paid call cannot be done, DO NOT submit the claim —
report back instead (per instruction: no claim for an integration
that hasn't passed).
