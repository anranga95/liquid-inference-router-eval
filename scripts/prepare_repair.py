"""Print a repair input for one archived finding. This command makes no model call."""
import argparse
import csv
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("parent_request")
args = parser.parse_args()
root = Path("results")
with (root / "requests.csv").open() as source:
    row = next((r for r in csv.DictReader(source) if r["request_id"] == args.parent_request), None)
item = next((r for r in json.loads((root / "repair-queue.json").read_text())
             if r["parent_request"] == args.parent_request), None)
if not row or not item:
    parser.error("no reviewed finding for this request")
def file_at(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], text=True)
path = f"tasks/{row['task']}.py"
prompt = ("Return the complete corrected Python module. Address the review findings.\n\n"
          + "Original specification:\n" + file_at(row["base_commit"], path)
          + "\nSubmitted code:\n" + file_at(item["candidate_sha"], path)
          + "\nReview findings:\n" + "\n".join(f["comment"] for f in item["findings"]))
print(json.dumps(dict(parent_request=args.parent_request, attempt_type="same-model repair",
                      required_served_model=row["model"], buyer_cap_usd=row["buyer_cap_usd"],
                      messages=[dict(role="user", content=prompt)]), indent=2))
