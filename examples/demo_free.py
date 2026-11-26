"""Free demo: catalog + free sample + the 402 handshake for `brief`.

No wallet, no payment, $0 spent. Run:
    .venv/bin/python examples/demo_free.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from blockchain_iq_langchain import create_blockchain_iq_tools

catalog_tool, tool = create_blockchain_iq_tools()

print("=== 1. Catalogue (first 6 lines) ===")
print("\n".join(catalog_tool.invoke({}).splitlines()[:6]))

print("\n=== 2. Free sample (Bitcoin network, no payment) ===")
out = json.loads(tool.invoke({"resource": "sample"}))
print("status:", out["status"], "| chain:", out["data"]["data"]["chain"])
print("title:", out["data"]["data"]["title"])
print("transactions:", out["data"]["data"]["transactions"])

print("\n=== 3. Paid resource without a signer (brief, $0.01) ===")
out = json.loads(tool.invoke({"resource": "brief"}))
print(json.dumps(out, indent=2))
print("\nNothing was paid. To actually pay, pass a signer with a small")
print("USDC balance on Base — see README.md 'Paid calls'.")
