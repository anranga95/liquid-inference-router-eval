"""Aggregate first attempts only when both platforms have a complete matched pair."""
import csv
from collections import defaultdict
from decimal import Decimal
from html import escape
from statistics import median

POLICIES = {"Architect Inference": ("economy", "balanced"), "OpenRouter": ("low", "medium")}


def match_key(row):
    return (row["task"], row["base_commit"], row["prompt_sha256"], row["test_sha256"],
            int(row["output_limit"]), Decimal(row["buyer_cap_usd"]))


def load_cohort(root):
    groups = defaultdict(dict)
    for platform, policies in POLICIES.items():
        files = [root / "requests.csv"] if platform == "Architect Inference" else sorted((root / "openrouter").glob("*.csv"))
        for path in files:
            with path.open() as stream:
                for row in csv.DictReader(stream):
                    if row["route"] not in policies or row.get("parent_request") or row.get("rerun_of"):
                        continue
                    if int(row["output_limit"]) != 8192 or Decimal(row["buyer_cap_usd"]) != Decimal("0.10"):
                        continue
                    if row.get("submission", "").startswith("HTTP ") and not row["settled_usd"]:
                        continue
                    group = groups[match_key(row)]
                    arm = (platform, row["route"])
                    if arm in group:
                        raise ValueError(f"Duplicate first attempt: {path}, {match_key(row)}, {arm}")
                    if row["passed"] not in ("True", "False") or not row["settled_usd"]:
                        raise ValueError(f"Missing settled outcome in {path}")
                    group[arm] = row
    return [group for group in groups.values() if len(group) == 4]


def render_scoreboard(root):
    cohort = load_cohort(root)
    summary, detail = [], []
    for platform, policies in POLICIES.items():
        for policy in policies:
            rows = [group[platform, policy] for group in cohort]
            if not rows:
                continue
            solves = sum(r["passed"] == "True" for r in rows)
            spend = sum(Decimal(r["settled_usd"]) for r in rows)
            scores = [int(r["confidence_out_of_5"]) for r in rows if r["confidence_out_of_5"]]
            cost = f"${spend/solves:.5f}" if solves else "—"
            rating = f"{sum(scores)/len(scores):g}/5 ({len(scores)} reviewed)" if scores else "No reviews"
            values = [platform, policy, f"{solves}/{len(rows)}", f"${spend:.5f}", cost,
                      f'{median(float(r["client_seconds"]) for r in rows):.1f} s', rating]
            summary.append(table_row(values))
            for r in rows:
                src = r.get("source") or "https://github.com/anranga95/liquid-inference-router-eval/blob/results/december-pilot/results/requests.csv"
                detail.append(table_row([r["task"], platform, policy, r["model"], r["passed"],
                                         r["settled_usd"], r["confidence_out_of_5"] or "—"],
                                        link=src))
    return dict(task_count=str(len(cohort)), scoreboard_rows="".join(summary), evidence_rows="".join(detail))


def table_row(values, link=None):
    cells = [escape(str(value)) for value in values]
    if link and link.startswith("https://github.com/"):
        cells[0] = f'<a href="{escape(link, quote=True)}">{cells[0]}</a>'
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def headline(root):
    with (root / "requests.csv").open() as source:
        architect = list(csv.DictReader(source))
    openrouter = []
    for path in sorted((root / "openrouter").glob("*.csv")):
        with path.open() as source:
            openrouter.extend(csv.DictReader(source))
    first = {match_key(r): r for r in architect if r["route"] == "balanced"
             and not r.get("parent_request") and not r.get("rerun_of")}
    pairs = [(first[match_key(r)], r) for r in openrouter if r["route"] == "auto-code-medium"
             and match_key(r) in first and not r.get("parent_request") and not r.get("rerun_of")]
    settled = [pair for pair in pairs if all(r["settled_usd"] for r in pair)]
    cards = []
    for index, label in enumerate(("Architect balanced", "OpenRouter Auto Code medium")):
        rows = [pair[index] for pair in settled]
        spend = sum(Decimal(r["settled_usd"]) for r in rows)
        solves = sum(r["passed"] == "True" for r in rows)
        ratio = f"${spend/solves:.5f}" if solves else "—"
        cards.append(f'<article><h3>{label}</h3><strong>{ratio}</strong> per solve'
                     f'<p>{solves}/{len(rows)} tasks solved · ${spend:.5f} spent</p></article>')
    return dict(hero_cards="".join(cards), pair_count=len(pairs), settled_pairs=len(settled),
                requests_total=len(architect)+len(openrouter), architect_total=len(architect),
                openrouter_total=len(openrouter))
