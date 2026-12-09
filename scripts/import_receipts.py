"""Export allowlisted fields from a local run. Supply its directory and output path."""
import csv
import hashlib
import re
import json
import sys
from pathlib import Path

*runs, destination = map(Path, sys.argv[1:])
if not runs:
    raise SystemExit("usage: import_receipts.py RUN [RUN ...] OUTPUT")
records = []
for run in runs:
    spec = json.loads((run / "spec.json").read_text())
    for outcome in json.loads((run / "outcomes.json").read_text()):
        folder = run / "requests" / outcome["request"]
        receipt = json.loads((folder / "normalized.json").read_text())
        request = json.loads((folder / "request.json").read_text())["payload"]
        transport = json.loads((folder / "response.json").read_text())
        response = transport["body"]
        choice = response["choices"][0]
        auto = receipt["addressing"].get("auto", {})
        content = choice["message"].get("content") or ""
        grade = run / outcome["tag"] / "grade.log"
        count = re.search(r"Ran (\d+) tests?", grade.read_text() if grade.exists() else "")
        records.append(dict(
            parent_request=outcome.get("parent_request", ""),
            prompt_sha256=hashlib.sha256(request["messages"][-1]["content"].encode()).hexdigest(),
            review_base="baseline/" + outcome["task"] if outcome["task"].startswith("more-itertools-") else "main",
            test_count=sum(int(n) for n in re.findall(r"Ran (\d+) tests?", grade.read_text())) if count else "", test_exit=outcome.get("returncode"),
            run=run.name, repository=spec.get("repository", "anranga95/liquid-inference-router-eval"),
            base_commit=spec["base"], test_sha256=spec["test_sha"],
            client_seconds=transport.get("client_elapsed_seconds"),
            completion_ms=receipt["service_timing"].get("completion_ms"),
            candidate=outcome["tag"], task=outcome["task"], route=outcome["policy"],
            request_id=outcome["request"], job_id=receipt["job_id"], model=receipt["served_model"],
            buyer_cap_usd=request["exchange"]["cap_usd"], receipt_cap_usd=receipt["price_cap_usd"],
            settled_usd=receipt["actual_cost_usd"], output_limit=request["max_completion_tokens"],
            output_tokens=response["usage"]["completion_tokens"],
            reasoning_tokens=response["usage"].get("completion_tokens_details", {}).get("reasoning_tokens"),
            finish=choice["finish_reason"], content_chars=len(content), passed=outcome["solved"],
            eligible=receipt["eligible_offer_count"], classified=auto.get("classification", {}).get("task"),
            score_field=auto.get("score_field"), score=auto.get("score"),
            routing_fallback=auto.get("routing_fallback"),
            higher_score_reason=(auto.get("higher_score") or {}).get("reason"),
            review_branch="review/" + outcome["tag"] if content.strip() else "",
        ))
with destination.open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=records[0])
    writer.writeheader()
    writer.writerows(records)
