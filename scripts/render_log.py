"""Build the standalone, offline experiment log."""
from string import Template
from phase2 import render as render_research
from scoreboard import headline, render_scoreboard
import csv
import json
from decimal import Decimal
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "results"
repo = "anranga95/liquid-inference-router-eval"
rows = [r for r in csv.DictReader((root / "requests.csv").open()) if r["repository"] in (repo, "astropy/astropy", "pydata/xarray", "pytest-dev/pytest")]
tasks = {t["instance_id"]:t for t in json.loads((root.parent/"manifests/difficulty-sample.json").read_text())["tasks"]}
by_id = {r["request_id"]: r for r in rows}
children = {r["parent_request"]: r for r in rows if r.get("parent_request")}
reruns = {"candidate-4":"candidate-9", "candidate-6":"candidate-10"}
reruns.update({by_id[r["rerun_of"]]["candidate"]: r["candidate"] for r in rows if r.get("rerun_of")})
def usd(value):
    return f"${Decimal(value):.9f}" if value != '' else 'Unsettled'
def options(values):
    return ''.join(f'<option>{escape(v)}</option>' for v in sorted(set(values)))
fixed = sum(r["passed"] == "True" for r in children.values())
repair_ids = set(children) | {r["request_id"] for r in children.values()}
repair_spend = sum(Decimal(by_id[k]["settled_usd"]) for k in repair_ids)
fix_cost = usd(repair_spend / fixed) if fixed else "undefined (0 fixes)"
attempts = []
for r in reversed(rows):
    parent = by_id.get(r.get("parent_request"))
    child = children.get(r["request_id"])
    tag = r["candidate"]
    kind = "Repair" if parent else "Rerun" if tag in reruns.values() else "Original"
    result = "Passed" if r["passed"] == "True" else "Failed" if r["test_exit"] else "No code"
    follow = "—"
    chain = "—"
    if parent or child:
        first, retry = (parent,r) if parent else (r,child)
        total = Decimal(retry["settled_usd"])
        ancestor = first
        while ancestor:
            total += Decimal(ancestor["settled_usd"])
            ancestor = by_id.get(ancestor["parent_request"])
        chain = usd(total)
        follow = ("Fixed" if retry["passed"]=="True" else "Unfixed")+" · "+(first if parent else retry)["candidate"]
    elif tag in reruns: follow = "Reran → "+reruns[tag]
    elif kind=="Rerun": follow = "From "+next(k for k,v in reruns.items() if v==tag)
    score = escape(r["confidence_out_of_5"]+"/5" if r["confidence_out_of_5"] else r["review_status"])
    if r["pr"]: score=f'<a href="{escape(r["pr"])}">{score}</a>'
    receipt = ''.join(f'<p><b>{k}</b> {escape(v)}</p>' for k,v in [('Request',r['request_id']),('LI job',r['job_id']),('Cap',r['buyer_cap_usd']+' USD'),('Output tokens',r['output_tokens']+' / '+r['output_limit']),('Finish',r['finish']),('Reviewed commit',r['reviewed_commit'] or '—')])
    t=tasks.get(r['task'])
    band=r.get('difficulty') or 'unrated'
    base_url=f'https://github.com/{repo}'
    if t:
        n=t['instance_id'].split('-')[-1]
        project=r["repository"].split("/")[-1]
        task_cell=f'<strong>{escape(project.capitalize())} · {escape(t["task"].splitlines()[0])}</strong><br><a href="{base_url}/blob/results/december-pilot/manifests/{project}/{n}/task.md">SWE-bench {n}</a> · <a href="{t["issue"]}">Issue</a> · <a href="{t["reference_pr"]}">Upstream fix</a>'
    else:
        task_cell=f'<a href="{base_url}/blob/{r["base_commit"]}/tasks/{r["task"]}.py">{escape(r["task"])} specification</a>'
    code=f'<a href="{r["pr"]}/files">PR #{r["pr"].split("/")[-1]} diff</a>' if r["pr"] else '—'
    if r.get('submission')=='No applicable diff': result='Invalid patch'
    if r.get('submission', '').startswith('HTTP '): result = escape(r['submission'])
    counts=f' {r["tests_passed"]}/{r["test_count"]}' if r.get("tests_passed") else ''
    cells=[f'<details><summary>{tag}</summary>{receipt}</details>',task_cell,band,code,r['route'],r['model'],f'<b class="{"good" if result=="Passed" else "bad"}">{result}{counts}</b>',score,usd(r['settled_usd']),f'{float(r["client_seconds"]):.2f} s',follow,chain]
    attempts.append(f'<tr data-difficulty="{band}" data-cost="{r["settled_usd"]}" data-policy="{escape(r["route"])}" data-tests="{result}" data-kind="{kind}">'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
assets = root.parent / "dashboard"
page = Template((assets / "page.html").read_text()).substitute(
    {**render_scoreboard(root), **headline(root)},
    styles=(assets / "styles.css").read_text(), filters=(assets / "filters.js").read_text(),
    attempt_rows="".join(attempts), policy_options=options(r["route"] for r in rows),
    log_summary=f"{len(rows)} requests · {sum(r['passed']=='True' for r in rows)} passing submissions · {usd(sum(Decimal(r['settled_usd']) for r in rows if r['settled_usd']))} settled",
    repair_summary=f"Repairs: {fixed}/{len(children)} fixed · {usd(repair_spend)} including originals · cost per fix: {fix_cost}",
)
for output in (root / "experiment-log.html", root.parent / "docs/archive.html"):
    output.write_text(page)

(root.parent / "docs/index.html").write_text(render_research(root, assets))
