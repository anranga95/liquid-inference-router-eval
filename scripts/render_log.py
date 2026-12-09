"""Render the private experiment ledger as a portable, offline HTML file."""
import csv
import json
from decimal import Decimal
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "results"
rows = list(csv.DictReader((root / "requests.csv").open()))
repairs = {r["parent_request"] for r in json.loads((root / "repair-queue.json").read_text())}
money = sum(Decimal(r["settled_usd"]) for r in rows)
solves = sum(r["passed"] == "True" for r in rows)
parts = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Liquid Inference · Experiment log</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f6f6f1;color:#192c2b;font:15px/1.5 system-ui}main{max-width:1500px;margin:auto;padding:4vw}h1{font:normal clamp(32px,5vw,62px) Georgia;margin:0}h2{font:normal 25px Georgia;margin:32px 0 12px}p{max-width:850px}.scroll{overflow:auto;background:white;border:1px solid #ccd4cf}table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #dae1dd}th{background:#203d3b;color:white;font-size:13px}td{font-variant-numeric:tabular-nums}small{display:block;color:#516766}a,summary{color:#175d59}summary{cursor:pointer}details{max-width:350px;overflow-wrap:anywhere}strong{white-space:nowrap}</style><main><h1>Liquid Inference experiment log</h1>''',
f'<p><b>{len(rows)} requests</b> · {solves} solves · ${money:f} settled · {len(repairs)} queued repairs</p>',
'<p>Each row is one billed attempt. A solve means the submission passed its task checks. Greptile confidence comes from the reviewed commit. Request time is client wall time.</p>']
groups = {}
for r in reversed(rows):
    groups.setdefault(r['repository'], []).append(r)
for repo, group in groups.items():
    parts.append(f'<h2>{escape(repo)}</h2><div class="scroll"><table><thead><tr>'+''.join(f'<th>{h}</th>' for h in ['Task / receipt','LI policy / served model','Settled USD','Time','Output tokens / limit','Tests','Greptile','Follow-up / correction'])+'</tr></thead><tbody>')
    for r in group:
        n=r['candidate']; task=r['task']; passed=r['passed']=='True'
        follow={'candidate-4':'Reran at 8,192 tokens → candidate-9','candidate-6':'Reran at 8,192 tokens → candidate-10','candidate-9':'Rerun of candidate-4','candidate-10':'Rerun of candidate-6'}.get(n,'None recorded')
        if r['request_id'] in repairs: follow='Repair queued · no corrected submission recorded'
        review=(f'<a href="{escape(r["pr"])}">{escape(r["confidence_out_of_5"])}/5</a>' if r['confidence_out_of_5'] else escape(r['review_status']))
        if r['findings']:review+=f'<small><a href="{escape(r["findings"].split()[0])}">Review finding</a></small>'
        tests=('Passed' if passed else 'Failed') if r['test_exit'] else 'No code to test'
        if n=='candidate-12': tests+=' · 10 focused, 933 full suite'
        receipt=''.join(f'<small>{label} · {escape(r[k] or "unreported")}</small>' for label,k in [('Request','request_id'),('LI job','job_id'),('Base','base_commit'),('Reviewed commit','reviewed_commit'),('Routing fallback','routing_fallback')])
        cells=[f'{escape(task)}<details><summary>{escape(n)}</summary>{receipt}</details>',f'{escape(r["route"])}<small>{escape(r["model"])}</small>',f'<strong>${Decimal(r["settled_usd"]):.9f}</strong><small>${Decimal(r["buyer_cap_usd"]):.2f} cap</small>',f'{float(r["client_seconds"]):.2f} s',f'{r["output_tokens"]} / {r["output_limit"]}<small>{escape(r["finish"])}</small>',tests,review,follow]
        parts.append('<tr>'+''.join(f'<td>{v}</td>' for v in cells)+'</tr>')
    parts.append('</tbody></table></div>')
parts.append('</main></html>')
(root/'experiment-log.html').write_text('\n'.join(parts))
