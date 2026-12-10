"""No-cost analysis of the native-routing first attempts across replicates 1 and 2.

Reads only committed evidence: the two quote-join CSVs (built by quote_link.py
join), the attempt records, their receipts and test logs, and the candidate
commits on origin. Writes results/phase2/analysis/REPLICATES-1-2.md and a
per-attempt CSV. Nothing is fetched or dispatched.

  python3 scripts/replicate_analysis.py

Three questions, kept apart:
  1. Greptile against the frozen tests.
  2. Spend per solve (known charges and unknown charges reported separately).
  3. Reported reasoning tokens against the bill.
Descriptive only: three tasks, one of them run twice. No venue ranking.
"""
import csv
import json
import re
import subprocess
from collections import OrderedDict, defaultdict
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / 'results' / 'phase2'
QUOTES = ROOT / 'quotes'
OUT = ROOT / 'analysis'
M = Decimal(1000000)
ANSI = re.compile(r'\x1b\[[0-9;]*m')
ARMS = ['cheapest', 'economy', 'balanced', 'premium', 'low', 'medium', 'high']
CELLS = OrderedDict([('xarray4629-native-01', 'xarray 4629 · r1'), ('astropy14365-native-01', 'Astropy 14365 · r1'),
                     ('astropy14365-quote-02', 'Astropy 14365 · r2'), ('astropy14369-native-01', 'Astropy 14369 · r1')])
SHORT = {'Architect': 'Architect', 'OpenRouter Auto Code': 'Auto Code'}
VENUES = ['Architect', 'OpenRouter Auto Code']


def dec(v):
    return None if v in (None, '') else Decimal(str(v))


def money(v, places=6):
    return '—' if v is None else f'${v:.{places}f}'


def local(url):
    marker = '/results/phase2/'
    return ROOT / url.split(marker, 1)[1] if url and marker in url else None


def git(*args):
    out = subprocess.run(['git', '-C', str(REPO), *args], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def record_for(row):
    name = f"{row['batch']}-{row['policy']}.json" if row['venue'] == 'Architect' else f"{row['batch']}-openrouter-{row['policy']}.json"
    return json.loads((ROOT / name).read_text())


def failing_tests(record):
    path = local(record.get('test_log_url'))
    if not path or not path.exists():
        return []
    text = ANSI.sub('', path.read_text(errors='replace'))
    return sorted(set(re.findall(r'^FAILED \S*::(\S+)', text, re.M)))


def output_rate(row, record):
    """Per-token output price actually applied: the Architect receipt's itemised
    output line, or the OpenRouter catalog list price (checked against the bill)."""
    if row['venue'] == 'Architect':
        receipt = json.loads(local(record['receipt_url']).read_text()) if local(record.get('receipt_url')) else {}
        split = (receipt.get('charge') or {}).get('split') or {}
        out = split.get('output') or {}
        if out.get('tokens'):
            total = sum((dec(v.get('usd', 0)) for v in split.values()), Decimal(0))
            return dec(out['usd']) / out['tokens'], total
        return None, None
    if row['quote_out_per_m']:
        return dec(row['quote_out_per_m']) / M, dec(row['billed_before_promotion_usd'])
    return None, None


def load():
    rows = []
    for name in ('quote-join.csv', 'quote-join-quote-02.csv'):
        rows += list(csv.DictReader((QUOTES / name).open()))
    out = []
    for r in rows:
        rec = record_for(r)
        a = dict(r)
        a['cell'] = r['batch']
        a['solved'] = r['solved'] == 'True'
        a['reviewable'] = r['greptile_score'] not in ('', None)
        a['greptile'] = int(r['greptile_score']) if a['reviewable'] else None
        a['settled'] = dec(r['settled_usd'])
        a['pre'] = dec(r['billed_before_promotion_usd'])
        a['unknown_charge'] = a['settled'] is None
        for k in ('input_tokens', 'output_tokens', 'reasoning_tokens'):
            a[k] = int(r[k]) if r[k] not in ('', None) else None
        a['effort'] = rec.get('effective_effort')
        probs = rec.get('router_selection_probabilities') or []
        hit = [p['probability'] for p in probs if p['model'] == rec.get('model') and p.get('effort') == rec.get('effective_effort')]
        a['pair_probability'] = hit[0] if hit else None
        a['failing'] = failing_tests(rec)
        commit = rec.get('patch_commit')
        a['tree'] = git('rev-parse', '-q', '--verify', f'{commit}^{{tree}}') if commit else None
        a['diff'] = git('diff', '--no-color', f'{commit}~1', commit) if commit else None
        rate, bill = output_rate(r, rec)
        a['out_rate'] = rate
        a['bill_for_share'] = bill
        a['reasoning_usd'] = rate * a['reasoning_tokens'] if rate is not None and a['reasoning_tokens'] is not None else None
        a['reasoning_share'] = a['reasoning_usd'] / bill if a['reasoning_usd'] is not None and bill else None
        if r['venue'] != 'Architect' and r['quote_in_per_m'] and a['input_tokens'] is not None and a['pre'] is not None:
            rebuilt = dec(r['quote_in_per_m']) / M * a['input_tokens'] + dec(r['quote_out_per_m']) / M * a['output_tokens']
            a['rebuild_error'] = abs(rebuilt - a['pre'])
        else:
            a['rebuild_error'] = None
        a['label'] = f"{SHORT[r['venue']]} {r['policy']}"
        out.append(a)
    order = list(CELLS)
    out.sort(key=lambda a: (order.index(a['cell']), VENUES.index(a['venue']), ARMS.index(a['policy'])))
    return out


def table(header, lines):
    return '\n'.join(['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
                     + ['| ' + ' | '.join(str(c) for c in l) + ' |' for l in lines])


def spend(group):
    known = sum((a['settled'] for a in group if a['settled'] is not None), Decimal(0))
    pre = sum((a['pre'] for a in group if a['pre'] is not None), Decimal(0))
    unknown = sum(a['unknown_charge'] for a in group)
    solves = sum(a['solved'] for a in group)

    def per(v):
        if unknown:
            return f'≥ {money(v / solves)} + {unknown} unknown' if solves else 'undefined: 0 solves'
        return money(v / solves) if solves else 'undefined: 0 solves'
    cash = money(known) + (f' + {unknown} unknown' if unknown else '')
    before = money(pre) + (f' + {unknown} unknown' if unknown else '')
    return len(group), solves, cash, per(known), before, per(pre)


def fmt_int(v):
    return 'unreported' if v is None else f'{v:,}'


def pct(v):
    return '—' if v is None else f'{v * 100:.0f}%'


def model_name(a):
    """Short display name: vendor prefix and date revision dropped (the CSV keeps the full ID)."""
    return re.sub(r'-20\d{6}$', '', re.sub(r'^[a-z0-9-]+/', '', a['model'])) if a['model'] else '—'


def build():
    attempts = load()
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ['cell', 'venue', 'policy', 'model', 'effort', 'pair_probability', 'tests_passed', 'tests_required', 'solved',
            'greptile', 'failing', 'tree', 'settled', 'pre', 'input_tokens', 'output_tokens', 'reasoning_tokens',
            'out_rate', 'reasoning_usd', 'reasoning_share', 'rebuild_error', 'request_id']
    with (OUT / 'replicates-1-2.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for a in attempts:
            w.writerow(['' if a[c] is None else ';'.join(a[c]) if isinstance(a[c], list) else a[c] for c in cols])

    n = len(attempts)
    reviewable = [a for a in attempts if a['reviewable']]
    scores = sorted({a['greptile'] for a in reviewable})
    rev_solved = [a for a in reviewable if a['solved']]
    rev_failed = [a for a in reviewable if not a['solved']]
    unreviewable = [a for a in attempts if not a['reviewable']]

    # 1. Greptile against the frozen tests
    by_cell = []
    for cell, name in CELLS.items():
        g = [a for a in attempts if a['cell'] == cell]
        rv = [a for a in g if a['reviewable']]
        by_cell.append((name, len(g), len(rv), sum(a['solved'] for a in rv), sum(not a['solved'] for a in rv),
                        ', '.join(f'{s}/5 ×{sum(a["greptile"] == s for a in rv)}' for s in sorted({a['greptile'] for a in rv})) or '—',
                        len(g) - len(rv)))
    fail_lines = []
    for a in rev_failed:
        fail_lines.append((CELLS[a['cell']], a['label'], model_name(a), f"{a['tests_passed']}/{a['tests_required']}",
                           ', '.join(f'`{t}`' for t in a['failing']) or '—', f"{a['greptile']}/5", f"[PR]({a['review_url']})" if a['review_url'] else '—'))

    # Distinct 14365 source trees
    trees = defaultdict(list)
    for a in attempts:
        if a['cell'].startswith('astropy14365') and a['tree']:
            trees[a['tree']].append(a)
    tree_lines = []
    for i, (tree, g) in enumerate(sorted(trees.items(), key=lambda kv: (-len(kv[1]), not kv[1][0]['solved'])), 1):
        diff = g[0]['diff'] or ''
        no_fix = bool(re.search(r'^\+.*"NO"', diff, re.M))
        cmd_fix = bool(re.search(r'^\+.*(IGNORECASE|\(\?i)', diff, re.M))
        bills = [a['pre'] for a in g if a['pre'] is not None]
        tree_lines.append((f'T{i} `{tree[:7]}`', '<br>'.join(f"{a['label']} · {model_name(a)} · {'r2' if 'quote-02' in a['cell'] else 'r1'}" for a in g),
                           f"{g[0]['tests_passed']}/{g[0]['tests_required']}", ', '.join(sorted({f"{a['greptile']}/5" for a in g})),
                           'yes' if cmd_fix else 'no', 'yes' if no_fix else 'no',
                           money(min(bills)) + (f' – {money(max(bills))}' if len(bills) > 1 else '')))
    same_correct = max((g for g in trees.values() if g[0]['solved']), key=len)
    same_wrong = max((g for g in trees.values() if not g[0]['solved']), key=len)

    # 2. Spend per solve
    arm_lines = []
    for v in VENUES:
        for arm in ARMS:
            g = [a for a in attempts if a['venue'] == v and a['policy'] == arm]
            if g:
                arm_lines.append((SHORT[v], arm, *spend(g)))
    venue_lines = [(SHORT[v], *spend([a for a in attempts if a['venue'] == v])) for v in VENUES]
    cell_lines = []
    for cell, name in CELLS.items():
        for v in VENUES:
            g = [a for a in attempts if a['cell'] == cell and a['venue'] == v]
            sol = [a for a in g if a['solved'] and a['pre'] is not None]
            cheapest_solve = min(sol, key=lambda a: a['pre']) if sol else None
            cell_lines.append((name, SHORT[v], *spend(g)[:3],
                               f"{money(cheapest_solve['pre'])} ({cheapest_solve['policy']})" if cheapest_solve else '—'))
    ac = [a for a in attempts if a['venue'] == 'OpenRouter Auto Code']
    ac_total = sum(a['settled'] for a in ac)
    ac_14369 = sum(a['settled'] for a in ac if a['cell'] == 'astropy14369-native-01')
    promoted = [a for a in attempts if a['settled'] is not None and a['pre'] is not None and a['settled'] < a['pre']]

    def reprow(g):
        return [(CELLS[a['cell']], a['label'], model_name(a), a['effort'] or '—', fmt_int(a['input_tokens']), fmt_int(a['output_tokens']),
                 fmt_int(a['reasoning_tokens']), money(a['pre'])) for a in g]

    # 3. Reasoning against the bill
    reason_lines = []
    for a in attempts:
        if a['input_tokens'] is None:
            continue
        reason_lines.append((CELLS[a['cell']], a['label'], model_name(a), a['effort'] or '—', fmt_int(a['reasoning_tokens']),
                             fmt_int(a['output_tokens']), '—' if a['out_rate'] is None else f"${a['out_rate'] * M:.4g}",
                             money(a['pre']), money(a['reasoning_usd']), pct(a['reasoning_share'])))
    ac_shares = [a['reasoning_share'] for a in ac if a['reasoning_share'] is not None]
    rebuild = [a['rebuild_error'] for a in ac if a['rebuild_error'] is not None]
    tier_lines = []
    for cell, name in CELLS.items():
        g = [a for a in ac if a['cell'] == cell]
        cheapest = min((a for a in g if a['pre'] is not None), key=lambda a: a['pre'])
        tier_lines.append((name, *[f"{model_name(a)} @ {a['effort'] or '?'}<br>{money(a['pre'])}"
                                   + ('' if a['pair_probability'] is None else f" · p={a['pair_probability']:.2f}") for a in g],
                           cheapest['policy']))
    low_cheapest = sum(t[-1] == 'low' for t in tier_lines)
    neon14365 = [a for a in same_correct if 'neon' in (a['model'] or '')]
    r1 = [a for a in attempts if a['cell'] == 'astropy14365-native-01']
    glm = next(a for a in r1 if a['venue'] == 'Architect' and a['policy'] == 'economy')
    neo = next(a for a in r1 if a['venue'] != 'Architect' and a['policy'] == 'low')

    doc = f"""# Replicates 1 and 2: Greptile, spend per solve and reasoning against the bill

Generated by `python3 scripts/replicate_analysis.py` from committed evidence only: the two quote-join tables ([replicate 1](../quotes/QUOTE-JOIN.md), [replicate 2](../quotes/QUOTE-JOIN-quote-02.md)), the attempt records, receipts, test logs and candidate commits. Per-attempt values are in [replicates-1-2.csv](replicates-1-2.csv). No request was sent to make this page.

**Scope.** {n} native first attempts in four cells: xarray 4629, Astropy 14365 and Astropy 14369 from replicate 1 (`*-native-01`), and Astropy 14365 again as replicate 2 (`astropy14365-quote-02`). Each cell has four Architect Auto policies (Codex) and three OpenRouter Auto Code tiers (Claude). Replicate 2 ran about 30 minutes apart across venues, so it is split in time. Duplicates, calibrations, repairs and the archived December protocol are excluded.

**How to read it.** Three tasks, one of them run twice, is descriptive. Nothing here ranks venues, and nothing here says what *caused* a cost or an outcome. Reported reasoning tokens help explain a bill. Unknown charges stay unknown and are never counted as zero.

## 1. Greptile against the frozen tests

{len(reviewable)} of {n} attempts produced a patch that applied and was reviewed. Greptile gave every one of them {' or '.join(f'{s}/5' for s in scores)}. The frozen tests split the same {len(reviewable)} patches into {len(rev_solved)} solves and {len(rev_failed)} failures. The other {len(unreviewable)} attempts had nothing to review: HTTP 524 timeouts, no applicable diff, or a lost response body.

{table(['Cell', 'Attempts', 'Reviewed patches', 'Test solves', 'Test failures', 'Greptile scores', 'No reviewable patch'], by_cell)}

**Every reviewed patch that failed the frozen tests still scored 5/5.**

{table(['Cell', 'Arm', 'Model', 'Tests', 'Failing tests', 'Greptile', 'Review'], fail_lines)}

**What the Astropy 14365 failures have in common.** The frozen test patch adds one case, `test_roundtrip[True]`, which lowercases every non-comment line of the QDP example. That includes the `NO` masked-value marker in the data rows. It is the only test the frozen test patch adds; the other eight already existed (`test_roundtrip[False]` is the original roundtrip test). All seven failing 14365 patches fail exactly this test. Each one makes the command regex case-insensitive but leaves the `v == "NO"` comparison case-sensitive. Every solving patch changes both. Greptile approved both kinds at 5/5.

**Distinct source trees on Astropy 14365.** Commits whose resulting source tree is byte-identical are grouped here, across models, venues and replicates.

{table(['Tree', 'Attempts', 'Tests', 'Greptile', 'Command case-insensitive', '`NO` case-insensitive', 'Billed before promotion'], tree_lines)}

{len(same_correct)} solving attempts from two models on two venues (Gemini 4 Neon on Auto Code, `claude-fable-latest` on Architect premium) produced the same tree. Its source change is line for line the upstream fix in [astropy#14365](https://github.com/astropy/astropy/pull/14365) (`re.IGNORECASE` on the line-type regex and `v.upper() == "NO"`), checked against the frozen `upstream_pr.diff` and PRs 57, 62 and 68. {len(same_wrong)} failing attempts from three models produced another.

**Reading.** On these tasks the frozen tests are the binding quality signal. Greptile works as a sanity layer that flags nothing on a plausible partial fix. In the archived December protocol, Greptile did score some failing patches below 5, including a failing 14365 Kimi patch at 3/5 ([PR 30](https://github.com/anranga95/liquid-inference-router-eval/pull/30)), but it also scored a failing 14365 patch 5/5 ([PR 33](https://github.com/anranga95/liquid-inference-router-eval/pull/33)). Those runs used a different protocol and are not pooled here.

## 2. Spend per solve

A solve means every pinned test passed. Every attempt's charge counts toward spend, including failures. *Cash* is what settled; Architect promotions zeroed {len(promoted)} charges, so the bill before promotion is shown beside it. A ratio with an unknown charge is a lower bound.

### By venue and arm, all four cells

{table(['Venue', 'Arm', 'Attempts', 'Test solves', 'Cash settled', 'Cash per solve', 'Before promotion', 'Before promotion per solve'], arm_lines)}

### By venue, all four cells

{table(['Venue', 'Attempts', 'Test solves', 'Cash settled', 'Cash per solve', 'Before promotion', 'Before promotion per solve'], venue_lines)}

These two totals are not a ranking. Astropy 14369 alone is {money(ac_14369)} of the {money(ac_total)} Auto Code spend ({pct(ac_14369 / ac_total)}) with no solve. On the Architect side, three timeouts have unknown charges, and promotions cover several bills.

### By cell

{table(['Cell', 'Venue', 'Attempts', 'Test solves', 'Cash settled', 'Cheapest solving attempt (before promotion)'], cell_lines)}

### The same correct code at different prices

Each attempt below produced the same 14365 source tree, which passed 9/9.

{table(['Cell', 'Arm', 'Model', 'Effort', 'Input', 'Output', 'Reasoning', 'Billed'], reprow(same_correct))}

The three Gemini 4 Neon attempts sent the same {neon14365[0]['input_tokens']:,} input tokens and returned the same code, but their bills were {' / '.join(money(a['pre']) for a in neon14365)}. The router chose Neon at effort {' / '.join(a['effort'] or '?' for a in neon14365)}. Reported reasoning was {' / '.join(fmt_int(a['reasoning_tokens']) for a in neon14365)} tokens. At the list price, input and output tokens rebuild each bill exactly, so the difference in bills is the difference in output tokens, nearly all of them reasoning.

The same failing tree also came at very different prices:

{table(['Cell', 'Arm', 'Model', 'Effort', 'Input', 'Output', 'Reasoning', 'Billed'], reprow(same_wrong))}

## 3. Reasoning tokens against the bill

*Reasoning share* is reported reasoning tokens times the output price actually applied, divided by the bill. For Auto Code, the output price is the catalog list price; rebuilding every Auto Code bill from list prices and token counts misses by at most {money(max(rebuild), 9) if rebuild else '—'}. For Architect, it is the receipt's itemised output line. Where reasoning is unreported (Fable premium, Solar xarray cheapest), the share is unknown.

{table(['Cell', 'Arm', 'Model', 'Effort', 'Reasoning', 'Output', 'Output $/1M', 'Billed', 'Reasoning $', 'Reasoning share'], reason_lines)}

On Auto Code, reasoning was {pct(min(ac_shares))}–{pct(max(ac_shares))} of each bill. Reasoning volume alone does not set the bill: on 14365 replicate 1, {glm['label']} ({model_name(glm)}) reported {fmt_int(glm['reasoning_tokens'])} reasoning tokens and was billed {money(glm['pre'])}, while {neo['label']} ({model_name(neo)}) reported {fmt_int(neo['reasoning_tokens'])} and was billed {money(neo['pre'])}. Their output prices differ by {neo['out_rate'] / glm['out_rate']:.0f}×.

### Tier name against bill on Auto Code

Each cell shows the model and effort the router chose for each tier, the bill, and the router's reported probability for that model and effort pair. The 14369-low body was lost, so its effort and probability are missing.

{table(['Cell', 'low', 'medium', 'high', 'Cheapest tier'], tier_lines)}

The low tier was the cheapest arm in {low_cheapest} of {len(tier_lines)} cells. Tiers draw from overlapping model and effort pools, so the tier name does not fix the model, the effort or the bill.

## What this cannot show

- Three tasks, one of them repeated: every number here describes these 28 attempts, not a venue.
- The task fixes are public. Every 14365 solve from Neon and Fable reproduces the merged upstream fix exactly, so these runs cannot separate solving from recall of a fix seen in training.
- Replicate 2 is split in time by about 30 minutes, and its Auto Code quotes are stale.
- Three Architect charges are unknown (HTTP 524), so Architect per-solve figures are lower bounds.
- Reasoning counts are unreported for `claude-fable-latest` and `solar-mini-4.5`, and reasoning is self-reported by each provider.
- Greptile ran with one configuration on blind PRs. These results say nothing about other reviewers or settings.
- Reasoning tokens explain a bill arithmetically. They do not show that more reasoning, a model, a provider or hardware caused a solve or a failure.
"""
    (OUT / 'REPLICATES-1-2.md').write_text(doc)
    return attempts


if __name__ == '__main__':
    a = build()
    print(f'{len(a)} attempts → {OUT / "REPLICATES-1-2.md"}')
