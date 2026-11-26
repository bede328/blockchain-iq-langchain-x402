"""LangChain tools for the Blockchain IQ x402 API.

Two tools, built with ``langchain_core`` ``StructuredTool``:

- ``blockchain_iq`` — call any catalogue resource by id (``brief``,
  ``macro``, ``sample``, ``stablecoins``, ...). Free resources return
  data immediately. Paid resources return the x402 payment terms when
  no signer is configured, and pay + retry when one is.
- ``blockchain_iq_catalog`` — list every resource with its price, so an
  agent can discover what exists before calling anything.

The tools never create a wallet and never hold a private key. To enable
paid calls, pass an ``eth_account`` Account (a dedicated wallet with a
small USDC balance on Base) as ``signer`` — or set the
``BLOCKCHAIN_IQ_PRIVATE_KEY`` env var (same pattern as the vendor's own
MCP server). Without a signer, paid calls are never attempted.
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from .client import (
    BlockchainIQClient,
    BlockchainIQError,
    PaymentRequired,
)


class BlockchainIQInput(BaseModel):
    resource: str = Field(
        description=(
            "Resource id from the Blockchain IQ catalogue, e.g. 'brief' "
            "($0.01, market brief: BTC/ETH/SOL/XRP prices + events), "
            "'macro' ($0.05), 'sample' (free), 'stablecoins' ($0.02). "
            "Use the blockchain_iq_catalog tool to list all ids + prices."
        )
    )
    params: dict = Field(
        default_factory=dict,
        description=(
            "Optional parameters for the resource, e.g. "
            "{'slug': 'bitcoin-network'} for 'dashboard', "
            "{'chain': 'solana'} for 'network', "
            "{'days': 7} for 'event-risk'. Omit for parameter-free "
            "resources such as 'brief' or 'sample'."
        ),
    )


def _tool_func(client: BlockchainIQClient, resource: str, params: dict) -> str:
    try:
        result = client.call(resource, params or {})
    except PaymentRequired as exc:
        return json.dumps(exc.as_dict(), indent=2)
    except BlockchainIQError as exc:
        return json.dumps({"status": "error", "error": str(exc)}, indent=2)
    out = {"status": "ok", "resource": resource, "data": result["data"]}
    if result.get("payment"):
        out["payment"] = result["payment"]
    return json.dumps(out, indent=2, default=str)


def _catalog_func(client: BlockchainIQClient) -> str:
    resources = client.list_resources()
    lines = [
        "Blockchain IQ x402 API — resources (no account, no API key; "
        "paid ones use x402 USDC on Base):"
    ]
    for r in resources:
        lines.append(
            f"- {r['id']}: {r['price']} — {r['title']}: {r['description']}"
        )
    return "\n".join(lines)


def create_blockchain_iq_tools(
    client: Optional[BlockchainIQClient] = None,
    signer: Any = None,
    max_usdc_per_call: float = 0.10,
    daily_budget_usd: float = 1.00,
) -> list[StructuredTool]:
    """Build the [catalog, data] tools.

    Args:
        client: reuse an existing client, or one is built from the
            other args.
        signer: optional ``eth_account`` Account for paid calls. If not
            given, ``BLOCKCHAIN_IQ_PRIVATE_KEY`` env var is honoured
            (a dedicated low-balance wallet only).
        max_usdc_per_call: per-call spend cap (default $0.10).
        daily_budget_usd: daily spend cap (default $1.00).
    """
    if client is None:
        if signer is None:
            key = os.environ.get("BLOCKCHAIN_IQ_PRIVATE_KEY")
            if key:
                from eth_account import Account

                signer = Account.from_key(key)
        client = BlockchainIQClient(
            max_usdc_per_call=max_usdc_per_call,
            daily_budget_usd=daily_budget_usd,
            signer=signer,
        )
    catalog_tool = StructuredTool.from_function(
        func=lambda: _catalog_func(client),
        name="blockchain_iq_catalog",
        description=(
            "List all Blockchain IQ x402 API resources with their price "
            "and a short description. Free resources: catalog, sample, "
            "free-dashboards, reports-index, research-index, "
            "dispatch-index. Paid resources cost $0.01-$19 per call in "
            "USDC on Base via x402. Call this first to pick a resource id "
            "before using blockchain_iq."
        ),
    )
    data_tool = StructuredTool.from_function(
        func=lambda resource, params=None: _tool_func(
            client, resource, params or {}
        ),
        name="blockchain_iq",
        description=(
            "Buy one call of crypto market data from Blockchain IQ "
            "(x402, no account/API key). Give a resource id from "
            "blockchain_iq_catalog plus optional params. Returns the "
            "data as JSON. Free resources return data directly. Paid "
            "resources ($0.01+ in USDC on Base) return the payment terms "
            "if no payer wallet is configured, and pay + return the data "
            "with the settlement transaction hash if one is."
        ),
        args_schema=BlockchainIQInput,
    )
    return [catalog_tool, data_tool]


def create_blockchain_iq_tool(*args: Any, **kwargs: Any) -> StructuredTool:
    """Convenience: just the ``blockchain_iq`` data tool."""
    return create_blockchain_iq_tools(*args, **kwargs)[1]
