"""Build the standalone, offline experiment log."""
import csv
import json
from decimal import Decimal
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "results"
repo = "anranga95/liquid-inference-router-eval"
rows = [r for r in csv.DictReader((root / "requests.csv").open()) if r["repository"] in (repo, "astropy/astropy")]
tasks = {t["instance_id"]:t for t in json.loads((root.parent/"manifests/difficulty-sample.json").read_text())["tasks"]}
by_id = {r["request_id"]: r for r in rows}
children = {r["parent_request"]: r for r in rows if r.get("parent_request")}
reruns = {"candidate-4":"candidate-9", "candidate-6":"candidate-10"}
def usd(value):
    return f"${Decimal(value):.9f}"
def options(values):
    return ''.join(f'<option>{escape(v)}</option>' for v in sorted(set(values)))
fixed = sum(r["passed"] == "True" for r in children.values())
repair_spend = sum(Decimal(by_id[k]["settled_usd"]) + Decimal(v["settled_usd"]) for k,v in children.items())
fix_cost = usd(repair_spend / fixed) if fixed else "undefined (0 fixes)"
page = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Router experiment log</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f8f9f6;color:#20342f;font:14px/1.45 system-ui,sans-serif}main{max-width:1520px;margin:auto;padding:clamp(16px,3vw,48px)}header{border-bottom:2px solid #254d42;padding-bottom:18px}h1{font:normal clamp(32px,4vw,52px)/1.1 Georgia;margin:10px 0}header a,summary,a{color:#17634e}header a{font:13px monospace}p{margin:6px 0}nav{display:flex;align-items:end;flex-wrap:wrap;gap:10px;margin:16px 0}label{font-size:12px;font-weight:600}input,select,button{font:inherit;padding:7px 10px;border:1px solid #b6c5bd;border-radius:5px;background:white;color:inherit;display:block}input{min-width:210px}output{margin-left:auto}.frame{overflow:auto;max-height:68vh;background:white;border:1px solid #bdcbc3;border-radius:6px}table{width:100%;border-collapse:separate;border-spacing:0;font-variant-numeric:tabular-nums}td:nth-child(2){max-width:340px;white-space:normal;min-width:160px}td,th{white-space:nowrap;text-align:left;padding:7px 11px;border-bottom:1px solid #e0e5df}th{position:sticky;top:0;background:#254b40;color:white;font-size:12px;z-index:1}tr:nth-child(even){background:#f5f7f4}small{font-size:11px;color:#52655b}summary,button{cursor:pointer}.good{color:#176444}.bad{color:#953c24}.note{color:#52655b;font-size:12px;margin-top:10px}details p{white-space:normal;max-width:320px;overflow-wrap:anywhere}#empty{padding:16px}</style>
<main><header><a href="https://github.com/anranga95/liquid-inference-router-eval">anranga95 / liquid-inference-router-eval</a><h1>Router experiment log</h1><a href="https://github.com/anranga95/liquid-inference-router-eval/blob/main/SWE-TASKS.md">Codex / Claude task tracker</a>''',
f'<p>{len(rows)} requests · {sum(r["passed"]=="True" for r in rows)} passing submissions · {usd(sum(Decimal(r["settled_usd"]) for r in rows))} settled</p><p class="note">Repairs: {fixed}/{len(children)} fixed · {usd(repair_spend)} including originals · cost per fix: {fix_cost}</p></header>',
'<nav><label>Search<input id="query" type="search" placeholder="Task, model or request ID"></label><label>Difficulty<select id="difficulty"><option value="">All difficulties</option><option>easy</option><option>medium</option><option>hard</option><option>unrated</option></select></label><label>Policy<select id="policy"><option value="">All policies</option>'+options(r["route"] for r in rows)+'</select></label><label>Tests<select id="tests"><option value="">All results</option><option>Passed</option><option>Failed</option><option>No code</option><option>Invalid patch</option></select></label><label>Attempt<select id="kind"><option value="">All attempts</option><option>Original</option><option>Rerun</option><option>Repair</option></select></label><button id="clear">Reset</button><output id="count" aria-live="polite"></output></nav>',
'<div class="frame" tabindex="0" aria-label="Scrollable experiment records"><table><thead><tr>'+''.join(f'<th>{s}</th>' for s in ['Attempt / receipt','Task / source','Difficulty','Candidate code','LI policy','Served model','Tests','Greptile','Cost (USD)','Time','Follow-up','Original + repair'])+'</tr></thead><tbody>']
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
        chain = usd(Decimal(first["settled_usd"])+Decimal(retry["settled_usd"]))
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
        task_cell=f'<strong>Astropy · {escape(t["task"].splitlines()[0])}</strong><br><a href="{base_url}/blob/results/december-pilot/manifests/astropy/{n}/task.md">SWE-bench {n}</a> · <a href="{t["issue"]}">Issue</a> · <a href="{t["reference_pr"]}">Upstream fix</a>'
    else:
        task_cell=f'<a href="{base_url}/blob/{r["base_commit"]}/tasks/{r["task"]}.py">{escape(r["task"])} specification</a>'
    code=f'<a href="{r["pr"]}/files">PR #{r["pr"].split("/")[-1]} diff</a>' if r["pr"] else '—'
    if r.get('submission')=='No applicable diff': result='Invalid patch'
    counts=f' {r["tests_passed"]}/{r["test_count"]}' if r.get("tests_passed") else ''
    cells=[f'<details><summary>{tag}</summary>{receipt}</details>',task_cell,band,code,r['route'],r['model'],f'<b class="{"good" if result=="Passed" else "bad"}">{result}{counts}</b>',score,usd(r['settled_usd']),f'{float(r["client_seconds"]):.2f} s',follow,chain]
    page.append(f'<tr data-difficulty="{band}" data-cost="{r["settled_usd"]}" data-policy="{escape(r["route"])}" data-tests="{result}" data-kind="{kind}">'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>')
page.append('''</tbody></table><p id="empty" hidden>No matching requests.</p></div><p class="note">Difficulty reflects SWE-bench human repair-time estimates. Cost per solve uses all charges in the filtered rows. Newest requests first. Open an attempt for its receipt. The hard Astropy reference fix passed 71/72 in this environment; its refraction test failed in IERS time interpolation. Original + repair shows total spend on that pair, including unsuccessful retries.</p></main>
<script>const get=id=>document.getElementById(id),rows=[...document.querySelectorAll('tbody tr')];function filter(){let n=0,spend=0,solves=0;for(const row of rows){row.hidden=!row.textContent.toLowerCase().includes(get('query').value.toLowerCase().trim())||['policy','tests','kind','difficulty'].some(k=>get(k).value&&row.dataset[k]!==get(k).value);if(!row.hidden){n++;spend+=Number(row.dataset.cost);solves+=Number(row.dataset.tests==="Passed")}}get('count').textContent=n+' of '+rows.length+' requests · '+solves+' solved · '+(solves?'$'+(spend/solves).toFixed(6):'undefined')+' per solve';get('empty').hidden=n!==0}document.querySelector('nav').oninput=filter;get('clear').onclick=()=>{document.querySelectorAll('input,select').forEach(x=>x.value='');filter()};filter()</script></html>''')
(root/"experiment-log.html").write_text('\n'.join(page))

public_dir = root.parent / "docs"
public_dir.mkdir(exist_ok=True)
(public_dir / "index.html").write_bytes((root / "experiment-log.html").read_bytes())
