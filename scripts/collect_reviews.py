"""Join the registered receipt rows to GitHub reviews without executing candidate code."""
import csv
import json
import re
import subprocess
from pathlib import Path

def gh(*args):
    return json.loads(subprocess.check_output(["gh", *args], text=True))

root = Path("results")
repo = gh("repo", "view", "--json", "nameWithOwner")["nameWithOwner"]
with (root / "receipts.csv").open() as source:
    rows = list(csv.DictReader(source))
repair_queue = []
for row in rows:
    branch = row["review_branch"]
    row.update(pr="", reviewed_commit="", confidence_out_of_5="", findings="", review_status=row.get("submission") or "empty submission")
    if not branch:
        continue
    prs = gh("pr", "list", "--base", row.get("review_base") or "main", "--head", branch, "--state", "all",
             "--json", "number,url,headRefOid,body,isCrossRepository")
    prs = [pr for pr in prs if not pr["isCrossRepository"]]
    row["review_status"] = "pending"
    if not prs:
        continue
    if len(prs) != 1:
        raise ValueError(f"Expected a unique candidate PR for {branch}")
    pr = prs[0]
    row["pr"] = pr["url"]
    sha = pr["headRefOid"]
    body = pr["body"].partition("<!-- greptile_comment -->")[2].partition("<!-- /greptile_comment -->")[0]
    score = re.search(r"<!-- greptile_confidence_score:([0-5]) -->", body)
    if not score or f"/commit/{sha})" not in body:
        continue
    endpoint = f"repos/{repo}/pulls/{pr['number']}"
    reviews = gh("api", "--paginate", "--slurp", endpoint + "/reviews")
    matching = [r for page in reviews for r in page if r["user"]["login"] == "greptile-apps[bot]" and r["commit_id"] == sha]
    if not matching:
        continue
    comments = gh("api", "--paginate", "--slurp", endpoint + "/comments")
    inline = [c for page in comments for c in page if c["user"]["login"] == "greptile-apps[bot]" and c["original_commit_id"] == sha]
    findings = [c["html_url"] for c in inline]
    if inline and not row.get("parent_request") and not any(r.get("parent_request") == row["request_id"] for r in rows):
        repair_queue.append(dict(parent_request=row["request_id"], model=row["model"],
                                 route=row["route"], task=row["task"], candidate_sha=sha,
                                 review_branch=branch, pr=pr["url"],
                                 findings=[dict(url=c["html_url"], path=c["path"],
                                                comment=c["body"].split("<details>")[0].strip()) for c in inline]))
    row.update(reviewed_commit=sha, confidence_out_of_5=score[1],
               findings=" ".join(findings), review_status=matching[-1]["state"])
with (root / "requests.csv").open("w", newline="") as target:
    writer = csv.DictWriter(target, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)

(root / "repair-queue.json").write_text(json.dumps(repair_queue, indent=2) + "\n")
