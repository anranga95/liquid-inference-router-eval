"""Close scored experimental alternatives once their results are committed."""
import csv
import subprocess

with open("results/requests.csv") as stream:
    for row in csv.DictReader(stream):
        if not row["reviewed_commit"] or not row["confidence_out_of_5"]:
            continue
        fields = subprocess.check_output([
            "gh", "pr", "view", row["pr"], "--json", "state,headRefOid,headRefName,baseRefName",
            "--jq", '[.state,.headRefOid,.headRefName,.baseRefName]|@tsv'
        ], text=True).strip().split("\t")
        if fields == ["OPEN", row["reviewed_commit"], row["review_branch"], row.get("review_base") or "main"] and fields[2].startswith("review/candidate-"):
            subprocess.run(["gh", "pr", "close", row["pr"]], check=True)
