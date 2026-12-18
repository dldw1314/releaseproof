"""Read-only audit of the published StudioNet experiment."""
import hashlib
import json
from pathlib import Path
from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

log = json.loads(Path("evidence.json").read_text())
if hashlib.sha256(Path("releaseproof.py").read_bytes()).hexdigest() != log["sha256"]:
    raise ValueError("Contract file differs from deployment input. Check line endings.")
client = create_client(chain=studionet, account=create_account())
for row in log["transactions"]:
    receipt = client.wait_for_transaction_receipt(row["hash"], wait_until="finalized",
                                                  interval=5000, retries=5)
    life = receipt["lifecycle"]
    if (life["state"], life["outcome"], receipt["txExecutionResultName"]) != (
        "finalized", "accepted", "FINISHED_WITH_RETURN"
    ):
        raise ValueError(row["hash"])
    if row["method"] == "deploy" and receipt["data"]["contract_address"].lower() != log["address"].lower():
        raise ValueError("Deployment address mismatch")
    if "report" in row:
        idx = row["report"]["index"]
        actual = client.read_contract(address=log["address"], function_name="get_history",
                                      args=[log["key"], idx])
        if json.loads(actual) != row["report"]:
            raise ValueError(f"History mismatch at {idx}")
    print(row["method"], row.get("report", {}).get("status", ""), row["hash"][:12], "OK")
