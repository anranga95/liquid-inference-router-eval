"""Label every Greptile score in the study with the review standard it was made under (METHODOLOGY.md section 7, v1.2).

  python3 scripts/review_labels.py      writes results/phase2/analysis/review-labels.csv and prints a summary

Scores are never edited; this index says how far each one can be trusted and compared:
- standard: `default-v0` (no rules file, before 2026-12-11), `v1` (rules file, column tier), `calib-01`/`calib-02`.
- baseline_leak: true for every review so far. Each review base held the pilot README naming the router study,
  and every review ran in the study repository, whose default branch describes the study. Blind baseline-v2 branches
  (METHODOLOGY v1.2) remove the first leak; the second needs a separate review repository.
- comparable: whether the score may enter a reviewer analysis next to v1.2 reviews: never for default-v0 (it penalises
  the missing tests the prompt forbids), and not for any leaked review until a re-review on blind baselines shows the leak
  made no difference (review study R2 in results/phase2/analysis/REVIEW-POLICY.md).
"""
import csv
import glob
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
OUT = REPO / 'results' / 'phase2' / 'analysis' / 'review-labels.csv'
FIELDS = ['source', 'batch', 'router', 'policy', 'label', 'tests', 'solved', 'greptile_score', 'greptile_tier', 'standard',
          'review_base', 'baseline_leak', 'comparable', 'pr_url']


def solved(r):
    return r.get('tests_passed') is not None and r['tests_passed'] == r['tests_required'] and r.get('test_exit') == 0


def rows():
    for f in sorted(glob.glob(str(REPO / 'results' / 'phase2' / '*.json'))):
        r = json.loads(pathlib.Path(f).read_text())
        if not isinstance(r, dict) or r.get('greptile_score') is None:
            continue
        m = REPO / 'manifests' / 'blocks' / r['batch'] / 'run.json'
        rv = (json.loads(m.read_text()).get('review') or {}) if m.exists() else {}
        standard = 'v1' if rv.get('config_sha256') else 'default-v0'
        yield {'source': 'block', 'batch': r['batch'], 'router': r.get('router') or r.get('venue'), 'policy': r.get('policy'),
               'label': pathlib.Path(f).stem, 'tests': f"{r.get('tests_passed')}/{r.get('tests_required')}", 'solved': solved(r),
               'greptile_score': r['greptile_score'], 'greptile_tier': r.get('greptile_tier') or 'base',
               'standard': standard, 'review_base': rv.get('baseline') or 'main or baseline/<task> (pilot)', 'baseline_leak': True,
               'comparable': False, 'pr_url': r.get('pr_url') or r.get('review_url')}
    for f in sorted(glob.glob(str(REPO / 'manifests' / 'review' / 'greptile-calib-*' / 'scores.json'))):
        name = pathlib.Path(f).parent.name.replace('greptile-', '')
        for c in json.loads(pathlib.Path(f).read_text()):
            if c.get('score') is None:
                continue
            p, q = (c.get('tests') or '/').split('/')
            yield {'source': 'calibration', 'batch': c['block'], 'router': c['label'].rsplit('-', 1)[0], 'policy': c['label'].rsplit('-', 1)[1],
                   'label': c['label'], 'tests': c.get('tests'), 'solved': p == q, 'greptile_score': c['score'],
                   'greptile_tier': c.get('tier'), 'standard': name, 'review_base': c.get('base'), 'baseline_leak': True,
                   'comparable': False, 'pr_url': c.get('pr')}


def main():
    out = list(rows())
    with OUT.open('w', newline='') as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(out)
    by = {}
    for r in out:
        k = (r['source'], r['standard'])
        by.setdefault(k, [0, 0])
        by[k][0] += 1
        by[k][1] += r['greptile_score'] == 5
    for k, (n, fives) in sorted(by.items()):
        print(f'{k[0]:12} {k[1]:11} {n:4} scores, {fives} at 5/5')
    print('wrote', OUT.relative_to(REPO), len(out), 'rows')


if __name__ == '__main__':
    main()
