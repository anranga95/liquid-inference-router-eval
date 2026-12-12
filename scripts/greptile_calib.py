"""Re-review chosen candidate patches under a Greptile rules file, on fresh PRs.

  python3 scripts/greptile_calib.py open   --calib manifests/review/<id>   calib baselines + one PR per candidate
  python3 scripts/greptile_calib.py scores --calib manifests/review/<id>   read Greptile's score on each calib PR

<id>/config.json is copied to .greptile/config.json on a calib copy of each task's baseline
(calib-<n>/<task>, copied from the blind baseline-v2/<task>), so the file is on both sides of every PR and never in a candidate's diff.
Candidates come from <id>/candidates.json (block + arm label); the patch is the block's frozen
pipeline/patches/<label>.diff, committed with the block's own blind commit message, title and body.
Opening PRs needs <id>/approval.json with the user's credit figure. The existing review PRs and baselines are not touched. Never reply to a Greptile comment: it learns
from replies, which would change the reviewer between blocks.
"""
import argparse
import json
import pathlib
import secrets
import subprocess
import tempfile

import block_pipeline as bp

REPO = bp.REPO


def git(*args, cwd):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def open_prs(calib, blocks):
    cfg = calib / 'config.json'
    cands = json.loads((calib / 'candidates.json').read_text())
    approval = json.loads((calib / 'approval.json').read_text()) if (calib / 'approval.json').exists() else None
    budget = bp.review_budget_problem(approval, json.loads(cfg.read_text()).get('effort'), len(cands))
    if budget:
        raise SystemExit(budget + f' ({calib}/approval.json)')
    out_path = calib / 'prs.json'
    done = json.loads(out_path.read_text()) if out_path.exists() else []
    tag = calib.name.rsplit('-', 1)[-1]
    wt = pathlib.Path(tempfile.mkdtemp()) / 'calib'
    git('worktree', 'add', '-q', '--detach', str(wt), 'HEAD', cwd=REPO)
    try:
        bases = {}
        for c in cands:
            if any(d['block'] == c['block'] and d['label'] == c['label'] for d in done):
                continue
            b = bp.Block(c['block'], blocks)
            rv = b.m['review']
            slug = rv['baseline'].split('/', 1)[1]
            base = f"calib-{tag}/{slug}"
            if base not in bases:
                blind = f'baseline-v2/{slug}'  # calibrations copy the blind baseline only (METHODOLOGY v1.2)
                git('fetch', '-q', 'origin', blind, cwd=wt)
                problem = bp.blind_problem(bp.tree_paths('FETCH_HEAD', wt), b.m['production_prefix'])
                if problem:
                    raise SystemExit(f'{blind}: {problem}')
                git('checkout', '-q', '--detach', 'FETCH_HEAD', cwd=wt)
                (wt / '.greptile').mkdir(exist_ok=True)
                (wt / '.greptile' / 'config.json').write_text(cfg.read_text())
                git('add', '.greptile/config.json', cwd=wt)
                git('commit', '-q', '-m', 'Add review rules', cwd=wt)
                git('push', '-q', 'origin', f'HEAD:refs/heads/{base}', cwd=wt)
                bases[base] = git('rev-parse', 'HEAD', cwd=wt)
            cand = 'cand-' + secrets.token_hex(4)  # says nothing about the venue or the setting
            git('checkout', '-q', '--detach', bases[base], cwd=wt)
            git('checkout', '-q', '-b', f'review/{cand}', cwd=wt)
            git('apply', '--recount', str((b.work / 'patches' / f"{c['label']}.diff").resolve()), cwd=wt)
            git('add', b.m['production_prefix'].rstrip('/'), cwd=wt)
            git('commit', '-q', '-m', rv['commit_message'], cwd=wt)
            git('push', '-q', 'origin', f'review/{cand}', cwd=wt)
            url = subprocess.run(['gh', 'pr', 'create', '--repo', bp.GH, '--base', base, '--head', f'review/{cand}',
                                  '--title', f"{rv['title']} · {cand}", '--body-file', str(REPO / rv['body_file'])],
                                 check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1]
            done.append({'block': c['block'], 'label': c['label'], 'cand': cand, 'base': base, 'base_sha': bases[base],
                         'sha': git('rev-parse', 'HEAD', cwd=wt), 'pr': url})
            out_path.write_text(json.dumps(done, indent=1) + '\n')
            print(c['block'], c['label'], '->', url)
    finally:
        subprocess.run(['git', 'worktree', 'remove', '--force', str(wt)], cwd=REPO)


def scores(calib):
    import re
    gh = lambda path: json.loads(subprocess.check_output(['gh', 'api', f'repos/{bp.GH}/{path}']))
    prs = json.loads((calib / 'prs.json').read_text())
    cands = {(c['block'], c['label']): c for c in json.loads((calib / 'candidates.json').read_text())}
    rows = []
    for p in prs:
        n = p['pr'].rsplit('/', 1)[1]
        pr = gh(f'pulls/{n}')
        desc = pr.get('body') or ''
        lrc = re.search(r'Last reviewed commit:.*?/commit/([0-9a-f]{40})', desc)
        m = re.search(r'greptile_confidence_score:(\d)', desc) if lrc and lrc.group(1) == p['sha'] else None
        findings = [{'path': c['path'], 'line': c.get('line'), 'body': re.sub(r'<[^>]+>', '', c['body'])[:400]}
                    for c in gh(f'pulls/{n}/comments') if 'greptile' in c['user']['login'] and c.get('commit_id') == p['sha']]
        tier = re.search(r'Review tier: ([a-z]+)', desc)
        c = cands[(p['block'], p['label'])]
        rows.append({**p, 'tests': c['tests'], 'default_pr': c['default_pr'], 'default_score': c['default_score'],
                     'expect': c['expect'], 'score': int(m.group(1)) if m else None, 'tier': (tier.group(1) if tier else 'base') if m else None, 'findings': findings})
        print(f"{p['block']:22} {p['label']:19} tests {c['tests']:8} default {c['default_score']}/5 -> rules {rows[-1]['score']}/5 at {rows[-1]['tier']} "
              f"({len(findings)} findings) expect {c['expect'].split(' (')[0]}")
    (calib / 'scores.json').write_text(json.dumps(rows, indent=1) + '\n')
    missing = [r for r in rows if r['score'] is None]
    print(f'{len(rows) - len(missing)}/{len(rows)} scored')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=('open', 'scores'))
    p.add_argument('--calib', required=True)
    p.add_argument('--blocks', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    a = p.parse_args(argv)
    calib = (REPO / a.calib).resolve()
    open_prs(calib, a.blocks) if a.command == 'open' else scores(calib)


if __name__ == '__main__':
    main()
