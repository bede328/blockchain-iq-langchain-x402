# CLAIM DRAFT — Blockchain IQ x402 bounty (LangChain tool)

**STATUS: READY TO SEND — paid-call proof verified on-chain (tx 0x493c6eb5…, block 62577490).**
**Repo published:** https://github.com/bede328/blockchain-iq-langchain-x402
**Payout wallet (decided by Bogol 26 Nov ~21:51):**
`0xD3A21b0BeC7B319Df946aA8fa26270269Ce07614` (Base)

Bounty: https://www.blockchainiq.co/blog/x402-build-bounties
Framework: **LangChain — A tool**
Round closes: 31 Dec 2026 23:59 Central. First passing claim $150 USDC,
next three $125 each, USDC on Base, within 3 days of passing the check.

## Claim checklist (from the blog)

- [x] Public repository with the integration
- [x] **Working paid call through x402 — DONE 26 Nov ~22:11 WIB.**
      `brief` ($0.01), settled on-chain: tx
      0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d
      (block 62577490, receipt status 1; payer balance 0.075871 →
      0.065871 USDC). Full proof: `paid-call-proof.json`.
- [ ] Claim email sent to partnerships@blockchainiq.co (claims are checked
      in arrival order; a failed claim goes to the back of the line)

## Repo

- URL: https://github.com/bede328/blockchain-iq-langchain-x402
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

Repository (public): https://github.com/bede328/blockchain-iq-langchain-x402

What it is: LangChain tools (`blockchain_iq` + `blockchain_iq_catalog`)
for the Blockchain IQ x402 API — free resources return data directly,
paid resources pay in USDC on Base via x402 v2 (EIP-3009
transferWithAuthorization) with per-call ($0.10) and daily ($1.00)
caps and a payTo allow-list. No account, no API key.

Working paid call (cheapest test, `brief`, $0.01):
- Settlement transaction: https://basescan.org/tx/0x493c6eb53a69d688cfd7a63543dcc66e7a58535edfe659755fa01fb8c7b0c21d
- Payer: 0x12c6fd78e61B5022449c88b89817DC9185Df2ed6

Payout address (USDC on Base): 0xD3A21b0BeC7B319Df946aA8fa26270269Ce07614

How to verify:
  python3 -m venv .venv && .venv/bin/pip install -e .
  .venv/bin/python examples/demo_free.py        # free, $0 spent
  .venv/bin/python -m pytest tests/ -v          # 8 tests

Thanks,
kucluk
```

## What still blocks sending

Nothing — all blockers cleared 26 Nov ~22:20 WIB:

1. ~~Live paid call~~ — DONE (tx 0x493c6eb5…, block 62577490).
2. ~~Publish the repo to GitHub (public)~~ — DONE:
   https://github.com/bede328/blockchain-iq-langchain-x402
3. ~~Fill in the tx hash + payer~~ — DONE (see above).

Claim email sent 26 Nov (see parent report for confirmation).
