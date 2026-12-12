"""The core matrix as one HTML page: rows are the 13 router settings, columns are full blocks (all 13 cells).

  python3 scripts/matrix_html.py      writes results/phase2/analysis/matrix.html

Each cell shows the outcome (METHODOLOGY.md section 1), the model served and the settled bill, read from the
committed records in results/phase2/*.json. An unknown charge is shown as unknown, never zero. Blocks with fewer
than 13 records (the early native columns) are listed under the table, not drawn.
"""
import collections
import glob
import html
import json
import math
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
OUT = REPO / 'results' / 'phase2' / 'analysis' / 'matrix.html'
VENUE = {'Architect': 'architect', 'OpenRouter Auto Code': 'auto-code', 'TypeSafe Jev Router': 'jev-router', 'OpenRouter Pareto Code': 'pareto-code'}
GROUPS = [('architect', 'Architect Auto', ('cheapest', 'economy', 'balanced', 'premium')),
          ('auto-code', 'OpenRouter Auto Code', ('low', 'medium', 'high')),
          ('jev-router', 'OpenRouter Jev Router', ('low', 'medium', 'high')),
          ('pareto-code', 'OpenRouter Pareto Code', ('low', 'medium', 'high'))]
MODELS = [('solar-mini', 'Solar Mini'), ('glm-5.3-flash', 'GLM Flash'), ('kimi', 'Kimi Pro'), ('fable', 'Fable'), ('gemini-4-neon', 'Neon'),
          ('gemini-4-hydrogen', 'Hydrogen'), ('gemini-2.5-flash-lite', 'Gemini 2.5 Flash Lite'), ('muse-wonder', 'Muse Wonder'), ('ergo', 'Ergo'),
          ('deepseek-v4.1-flash', 'DeepSeek Flash'), ('gpt-6.2-sol', 'GPT-6.2 Sol'), ('gpt-6.2-astra', 'GPT-6.2 Astra'),
          ('gpt-6.1-terra', 'GPT-6.1 Terra'), ('haiku', 'Haiku 5.5'), ('opus', 'Opus 5.5'), ('sonnet', 'Sonnet 5.5'), ('aplomb', 'Aplomb')]
BAND = {'easy': 0, 'medium': 1, 'hard': 2}
REPO_NAME = {'pydata': 'xarray', 'astropy': 'Astropy', 'pytest-dev': 'pytest'}


def short(model):
    if not model:
        return None
    m = re.sub(r'-20\d{6}$', '', model.split('/')[-1])
    return next((v for k, v in MODELS if k in m), m)


def outcome(r):
    st, tp, tr = r['status'], r.get('tests_passed'), r.get('tests_required')
    if st == 'Applied':
        return ('solved', 'Solved') if tp == tr and r.get('test_exit') == 0 else ('failed', f'Failed {tp}/{tr}')
    if st in ('No applicable diff', 'No diff block'):
        return 'none', 'No usable patch'
    if '524' in st:
        return 'none', 'Timeout'
    if '503' in st:
        return 'none', 'Overloaded (503)'
    if 'lost' in st.lower():
        return 'none', 'Response lost'
    return 'none', st


def price(r):
    """(USD, waived) for a cell: the settled bill, or for a charge a promotion waived, the itemised bill before it
    (supplier plus fee from the receipt), so a free call still shows what the routed model cost. None if unknown."""
    if r.get('settled_usd') is None:
        return None, False
    rc_path = REPO / 'results' / 'phase2' / 'evidence' / (r.get('receipt_url') or '').split('/evidence/')[-1]
    rc = json.loads(rc_path.read_text()) if r.get('receipt_url') and rc_path.exists() else {}
    ch = rc.get('charge') or (rc.get('exchange') or {}).get('charge') or {}
    if ch.get('promotion_discount_usd') and 'supplier_usd' in ch:
        return ch['supplier_usd'] + ch.get('fee_usd', 0), True
    return r['settled_usd'], False


def usd(v):
    """Enough decimals for two significant figures, at least three: $0.000059, $0.0019, $0.029, $0.235, $1.932."""
    if v is None:
        return 'charge unknown'
    if v == 0:
        return '$0.000000'
    return f'${v:.{max(3, 1 - math.floor(math.log10(v)))}f}'


def load():
    recs = [r for r in (json.loads(pathlib.Path(f).read_text()) for f in glob.glob(str(REPO / 'results' / 'phase2' / '*.json')))
            if isinstance(r, dict) and 'batch' in r]
    per = collections.defaultdict(list)
    for r in recs:
        per[r['batch']].append(r)
    full = {b: rs for b, rs in per.items() if len(rs) == 13}
    partial = sorted(b for b, rs in per.items() if len(rs) != 13)
    cols = []
    for b, rs in full.items():
        r0 = rs[0]
        org, rest = r0['task'].split('__')
        num = rest.rsplit('-', 1)[1]
        cells = {(VENUE[r['venue']], r['policy']): r for r in rs}
        cols.append({'batch': b, 'band': r0['difficulty'], 'repo': REPO_NAME.get(org, org), 'num': num, 'cells': cells})
    cols.sort(key=lambda c: (BAND.get(c['band'], 9), c['repo'], int(c['num']), c['batch']))
    seen = collections.Counter((c['repo'], c['num']) for c in cols)
    run = collections.Counter()
    for c in cols:
        run[(c['repo'], c['num'])] += 1
        c['run'] = run[(c['repo'], c['num'])] if seen[(c['repo'], c['num'])] > 1 else None
    return cols, partial


def page(cols, partial):
    e = html.escape
    total = sum(len(c['cells']) for c in cols)
    solved = sum(outcome(r)[0] == 'solved' for c in cols for r in c['cells'].values())
    known = sum(price(r)[0] or 0 for c in cols for r in c['cells'].values())
    waived_total = sum(price(r)[0] for c in cols for r in c['cells'].values() if price(r)[1])
    unknown = sum(r['settled_usd'] is None for c in cols for r in c['cells'].values())
    head = ''.join(f'<th><span class="band">{e(c["band"].capitalize())}{" · run " + str(c["run"]) if c["run"] else ""}</span>'
                   f'{e(c["repo"])} #{e(c["num"])}</th>' for c in cols)
    body = []
    for key, label, policies in GROUPS:
        for i, p in enumerate(policies):
            row = f'<tr class="{"first" if i == 0 else ""}">'
            if i == 0:
                row += f'<th class="group {key}" rowspan="{len(policies)}">{e(label)}</th>'
            row += f'<th class="setting">{e(p)}</th>'
            for c in cols:
                r = c['cells'].get((key, p))
                if not r:
                    row += '<td class="cell notrun"><b>not run</b></td>'
                    continue
                kind, text = outcome(r)
                model = short(r.get('model'))
                v, waived = price(r)
                row += (f'<td class="cell {kind}"><b>{e(usd(v))}{"*" if waived else ""}</b>'
                        f'<span>{e(text)}{" · " + e(model) if model else ""}</span></td>')
            body.append(row + '</tr>')
    foot = '<tr class="total"><th colspan="2">Solved · known spend</th>' + ''.join(
        f'<td>{sum(outcome(r)[0] == "solved" for r in c["cells"].values())} of 13<span>'
        f'${sum(price(r)[0] or 0 for r in c["cells"].values()):.2f}'
        f'{" + " + str(n) + " unknown" if (n := sum(r["settled_usd"] is None for r in c["cells"].values())) else ""}</span></td>'
        for c in cols) + '</tr>'
    note = ('Earlier columns with only the Architect and Auto Code rows (' + ', '.join(e(p) for p in partial) +
            ') are in the records but not drawn: each of those tasks now has a full 13-setting block.') if partial else ''
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Router cost matrix</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;color:#1a1a1a;margin:32px;background:#fff}}
h1{{font-size:26px;font-weight:500;margin:0 0 6px}} p.sub{{color:#666;font-size:15px;margin:0 0 24px}}
table{{border-collapse:separate;border-spacing:6px}} th{{font-weight:400}}
thead th{{font-size:14px;text-align:center;vertical-align:bottom;padding-bottom:4px;white-space:nowrap}}
.band{{display:block;color:#666;font-size:12px}}
th.group{{font-size:15px;text-align:center;width:110px;padding-right:6px}} th.architect{{color:#2b6fd1}} th.auto-code,th.jev-router,th.pareto-code{{color:#d4652a}}
th.setting{{text-align:right;font-size:14px;padding-right:6px}} tr.first th.group,tr.first th.setting,tr.first td{{border-top:0}}
tbody tr.first td,tbody tr.first th{{padding-top:0}}
td.cell{{width:128px;height:56px;text-align:center;border-radius:3px;font-size:11px;line-height:1.35;padding:4px}}
td.cell b{{display:block;font-weight:500;font-size:15px;margin-bottom:3px;font-variant-numeric:tabular-nums}}
.solved{{background:#dcefe2;color:#1f5d36}} .failed{{background:#f8e5c2;color:#6b4708}} .none{{background:#ececec;color:#444}}
.notrun{{border:1px dashed #ccc;color:#aaa}}
tr.total th{{text-align:right;font-size:13px;color:#666}} tr.total td{{text-align:center;font-size:13px}} tr.total td span{{display:block;color:#666;font-size:11px}}
.legend{{font-size:12px;color:#666;margin:16px 0 0}} .legend i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 12px;vertical-align:-1px}}
p.note{{font-size:12px;color:#666;max-width:1100px}}
</style></head><body>
<h1>{solved} of {total} first attempts passed every test</h1>
<p class="sub">One request per router setting per task, no retries; every column is one block sent to all 13 settings in one window. Each cell shows the outcome, the model served and the bill. Known spend ${known:.2f} at list price, plus {unknown} charges unknown.</p>
<table><thead><tr><th></th><th></th>{head}</tr></thead><tbody>{"".join(body)}</tbody><tfoot>{foot}</tfoot></table>
<p class="legend"><i class="solved"></i>Solved: every required test passes<i class="failed"></i>Failed: patch applies, some tests fail<i class="none"></i>No usable patch, empty response, timeout or error</p>
<p class="note">* Architect's free promotion waived this charge, so $0 was paid; the cell shows the itemised bill before the promotion (supplier plus fee, from the receipt). Waived in all: ${waived_total:.6f}.</p>
<p class="note">Outcomes are graded by the frozen tests alone (METHODOLOGY v1.2). Bills are settled charges; an unknown charge is never shown as $0. xarray #6992: all 11 applicable patches fix the crash the issue reports but fail 12 tests for behaviour the issue never describes. {note}</p>
<p class="note">Generated by scripts/matrix_html.py from results/phase2/*.json.</p>
</body></html>
'''


def main():
    cols, partial = load()
    OUT.write_text(page(cols, partial))
    print('wrote', OUT.relative_to(REPO), len(cols), 'columns')


if __name__ == '__main__':
    main()
