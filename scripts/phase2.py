"""Render the research dashboard from phase-two receipts and the frozen billing audit."""
import csv
import json
from decimal import Decimal
from html import escape
from pathlib import Path
from string import Template

ARMS = {
    "Architect": ["cheapest", "economy", "balanced", "premium"],
    "OpenRouter Auto Code": ["low", "medium", "high"],
    "TypeSafe Jev Router": ["low", "medium", "high"],
    "OpenRouter Pareto Code": ["low", "medium", "high"],
    "Cloudflare AI Gateway Auto": ["default"],
}
FIELDS = """batch task repository difficulty replicate venue policy model provider hardware
base_commit prompt_sha256 tests_sha256 grader_image request_id receipt_url
requested_effort effective_effort reasoning_budget output_limit effective_output_limit
input_tokens output_tokens reasoning_tokens cached_tokens quote_input_per_m quote_output_per_m
settled_usd latency_s status tests_passed tests_required test_exit greptile_score
reviewed_commit pr_url patch_commit""".split()


def cells(values):
    return "<tr>" + "".join("<td>" + escape(str(x)) + "</td>" for x in values) + "</tr>"


def records(root):
    seen = set()
    fingerprints = {}
    rows = []
    for path in sorted((root / "phase2").glob("*.json")):
        r = json.loads(path.read_text())
        if set(FIELDS) - r.keys() or r["policy"] not in ARMS.get(r["venue"], []):
            raise ValueError(f"Invalid phase-two record: {path}")
        group = (r["batch"], r["task"], r["replicate"])
        fingerprint = tuple(r[k] for k in ("base_commit", "prompt_sha256", "tests_sha256", "grader_image"))
        key = (*group, r["venue"], r["policy"])
        if key in seen or not all(fingerprint) or fingerprints.setdefault(group, fingerprint) != fingerprint:
            raise ValueError(f"Duplicate cell or mismatched inputs: {path}")
        seen.add(key)
        if r["greptile_score"] is not None and (r["greptile_score"] not in range(6) or
                not r["reviewed_commit"] or r["reviewed_commit"] != r["patch_commit"] or not r["pr_url"]):
            raise ValueError(f"Unverified review: {path}")
        if r["tests_required"] <= 0 or not r["request_id"] or not r["receipt_url"]:
            raise ValueError(f"Missing grading or request identity: {path}")
        rows.append(r)
    return rows


def render(root, assets):
    rows = records(root)
    summary = []
    attempts = []
    def solved(r):
        return r["test_exit"] == 0 and r["tests_passed"] == r["tests_required"]
    for venue, arms in ARMS.items():
        for arm in arms:
            subset = [r for r in rows if r["venue"] == venue and r["policy"] == arm]
            wins = sum(map(solved, subset))
            def per_solve(key, money=False, denominator=wins):
                if not denominator or any(r[key] is None for r in subset):
                    return "—"
                value = sum(Decimal(str(r[key])) for r in subset) / denominator
                return f"${value:.5f}" if money else f"{value:,.1f}"
            scores = [r["greptile_score"] for r in subset if r["greptile_score"] is not None]
            reviewed_solves = sum(solved(r) and r["greptile_score"] == 5 for r in subset)
            pending = any(solved(r) and r["greptile_score"] is None for r in subset)
            qualified = 0 if pending else reviewed_solves
            total_cost = "—" if not subset or any(r["settled_usd"] is None for r in subset) else f"${sum(Decimal(str(r['settled_usd'])) for r in subset):.5f}"
            total_reason = "—" if not subset or any(r["reasoning_tokens"] is None for r in subset) else f"{sum(r['reasoning_tokens'] for r in subset):,}"
            summary.append(cells([venue, arm, len(subset), wins, total_cost, total_reason, per_solve("settled_usd", True),
                                  per_solve("reasoning_tokens"), f"{sum(scores)/len(scores):.1f}/5 ({len(scores)})" if scores else "—", reviewed_solves, per_solve("settled_usd", True, qualified), per_solve("reasoning_tokens", denominator=qualified)]))
    for r in rows:
        attempt = cells([r[k] if r.get(k) is not None else "—" for k in ("batch","repository","task","difficulty","venue","policy","model","provider","reasoning_tokens","settled_usd","latency_s","quote_age_s","tests_passed","tests_required","greptile_score","status")])
        links = []
        for key, label in (("pr_url", "PR"), ("receipt_url", "Receipt"), ("test_log_url", "Tests"), ("quote_manifest_url", "Quotes")):
            url = r.get(key) or ""
            if url.startswith("https://"):
                links.append(f'<a href="{escape(url, quote=True)}">{label}</a>')
        attempts.append(attempt[:-5] + "<td>" + " · ".join(links) + "</td></tr>")
    def read(path):
        with path.open() as f:
            return list(csv.DictReader(f))
    li = {r["request_id"]:r for r in read(root/"requests.csv")}
    history = []
    for pair in read(root/"archive/kimi-five-costs.csv"):
        a = li[pair["architect_request"]]
        o, = [r for r in read(root/"openrouter"/(pair["task"]+".csv")) if r["route"]=="medium"]
        for prefix, label, r in [("architect","Architect balanced",a),("openrouter","OpenRouter Auto medium",o)]:
            history.append(cells([a["task"],label,pair[prefix+"_provider"],pair[prefix+"_reasoning"],
                                  pair[prefix+"_visible"],"$"+pair[prefix+"_usd"],
                                  "Solved" if r["passed"]=="True" else "Unsolved",r["confidence_out_of_5"] or "—"]))
    return Template((assets/"research.html").read_text()).substitute(
        styles=(assets/"styles.css").read_text(), count=len(rows), solves=sum(map(solved,rows)),
        summary="".join(summary), history="".join(history), attempts="".join(attempts) or '<tr><td colspan="17">Awaiting the first authorized batch.</td></tr>')
