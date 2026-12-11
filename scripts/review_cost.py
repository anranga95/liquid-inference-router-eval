"""Review cost against inference cost, per block, from the committed records.

  python3 scripts/review_cost.py [--out results/phase2/analysis/review-cost.json]

Greptile prices a review in credits (Base 1, Plus 3, Apex 10) at $1 per credit on the Pro plan,
whatever the patch size. Inference is each cell's settled bill; unknown bills are counted, not zeroed.
"""
import argparse
import glob
import json
import pathlib
import statistics

REPO = pathlib.Path(__file__).resolve().parent.parent
TIERS = {'base': 1, 'plus': 3, 'apex': 10}
USD_PER_CREDIT = 1.0


def solved(r):
    return r.get('status') == 'Applied' and r.get('tests_passed') is not None and r['tests_passed'] == r.get('tests_required') and r.get('test_exit') in (0, None)


def block_rows():
    blocks = sorted(p.parent.name for p in (REPO / 'manifests' / 'blocks').glob('*/run.json'))
    out = []
    for b in blocks:
        recs = [json.loads(pathlib.Path(p).read_text()) for p in glob.glob(str(REPO / 'results' / 'phase2' / f'{b}-*.json'))]
        recs = [r for r in recs if r.get('experiment_id') == b]
        if not recs:
            continue
        known = [r['settled_usd'] for r in recs if r.get('settled_usd') is not None]
        applicable = [r for r in recs if r.get('status') == 'Applied']
        wins = [r for r in recs if solved(r)]
        out.append({
            'block': b, 'cells': len(recs), 'inference_known_usd': round(sum(known), 6),
            'inference_unknown_cells': len(recs) - len(known), 'applicable_patches': len(applicable), 'test_solves': len(wins),
            'median_cell_usd': round(statistics.median(known), 6) if known else None,
            'cheapest_solve_usd': round(min((r['settled_usd'] for r in wins if r.get('settled_usd') is not None), default=float('nan')), 6) if wins else None,
            'review_usd_all_applicable': {t: len(applicable) * c * USD_PER_CREDIT for t, c in TIERS.items()},
            'review_usd_solves_only': {t: len(wins) * c * USD_PER_CREDIT for t, c in TIERS.items()},
        })
    return out


def markdown(rows):
    tot = {k: sum(r[k] for r in rows) for k in ('cells', 'inference_known_usd', 'inference_unknown_cells', 'applicable_patches', 'test_solves')}
    lines = ['| Block | Cells | Inference (known) | Unknown | Applicable patches | Test solves | Cheapest solve | Base review, all applicable | ×inference |',
             '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        base = r['review_usd_all_applicable']['base']
        ratio = f"{base / r['inference_known_usd']:.0f}×" if r['inference_known_usd'] else '—'
        cs = '—' if r['cheapest_solve_usd'] is None else f"${r['cheapest_solve_usd']:.4f}"
        lines.append(f"| {r['block']} | {r['cells']} | ${r['inference_known_usd']:.3f} | {r['inference_unknown_cells']} | {r['applicable_patches']} | {r['test_solves']} | {cs} | ${base:.0f} | {ratio} |")
    base_all = tot['applicable_patches'] * TIERS['base']
    lines.append(f"| **All** | {tot['cells']} | **${tot['inference_known_usd']:.2f}** | {tot['inference_unknown_cells']} | {tot['applicable_patches']} | {tot['test_solves']} | | **${base_all:.0f}** | **{base_all / tot['inference_known_usd']:.0f}×** |")
    return '\n'.join(lines), tot


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', default=str(REPO / 'results' / 'phase2' / 'analysis' / 'review-cost.json'))
    a = p.parse_args(argv)
    rows = block_rows()
    table, tot = markdown(rows)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({'tiers_credits': TIERS, 'usd_per_credit': USD_PER_CREDIT, 'blocks': rows, 'totals': tot}, indent=1) + '\n')
    print(table)
    s = tot['test_solves']
    inf = tot['inference_known_usd']
    print(f"\ncost per test solve: inference only ${inf / s:.3f}; "
          + '; '.join(f"+{t} review of every applicable patch ${(inf + tot['applicable_patches'] * c) / s:.2f}" for t, c in TIERS.items())
          + '; ' + '; '.join(f"+{t} review of test solves only ${(inf + s * c) / s:.2f}" for t, c in TIERS.items()))


if __name__ == '__main__':
    main()
