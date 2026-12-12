"""Everything after dispatch for one block, for every venue, from one manifest.

  python3 scripts/block_pipeline.py extract    --block <id>   first fenced diff of each response; production paths only; apply check
  python3 scripts/block_pipeline.py grade      --block <id>   the task's frozen grade_docker.sh on each applicable patch (local Docker)
  python3 scripts/block_pipeline.py rules-baseline --block <id>   create blind baseline-v2/<task> (license + production files + rules file at review.tier)
  python3 scripts/block_pipeline.py blind-baseline --block <id>   the same for a block that ran on an older baseline (run.json unchanged)
  python3 scripts/block_pipeline.py review-prs --block <id>   one blind review PR per applicable patch (pushes branches, opens PRs)
  python3 scripts/block_pipeline.py request-reviews --block <id>   ask Greptile again (one '@greptileai review' comment) on PRs it has not reviewed
  python3 scripts/block_pipeline.py reviews    --block <id>   read Greptile's score for each PR, only if it reviewed the candidate commit
  python3 scripts/block_pipeline.py records    --block <id>   results/phase2 records and allowlisted receipts
  python3 scripts/block_pipeline.py status     --block <id>   one line per arm

The manifest is manifests/blocks/<id>/run.json (see RUNBOOK.md). Dispatch output is read from
<blocks>/<id>/ as scripts/openrouter_block.py wrote it; working files go to <blocks>/<id>/pipeline/.
Nothing here sends an inference request. `rules-baseline`, `blind-baseline`, `review-prs` and `request-reviews` are the only steps that publish anything.
Review PRs are opened only on a blind baseline and never for a tests-only block (review.reviewed false).
Reasoning text is never copied into a receipt. A value that was not observed stays null: an unknown
bill is never written as zero.
"""
import argparse
import hashlib
import json
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import os
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import openrouter_block as ob  # noqa: E402

GH = 'anranga95/liquid-inference-router-eval'
BR = f'https://github.com/{GH}/blob/results/december-pilot/results/phase2'
STATUS = {'applicable': 'Applied', 'apply_failed': 'No applicable diff', 'empty_response': 'Empty response', 'no_diff_block': 'No diff block',
          'non_production_paths': 'Non-production paths', 'unreadable_response': 'Response lost; not graded'}
AUTO_CODE_ECHO = {'low': 'auto-code-low', 'medium': 'auto-code', 'high': 'auto-code-high'}
FILE_SLUG = {'auto-code': 'openrouter'}  # record and evidence names used since the first blocks
QUOTE_KEYS = ('experiment_id', 'quote_capture_run_id', 'quote_capture_role', 'quote_manifest', 'quote_manifest_sha256',
              'quote_age_at_dispatch_s', 'clock_offset_s', 'quote_evidence_at_dispatch', 'other_pre_captures')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path, default=None):
    path = pathlib.Path(path)
    return json.loads(path.read_text()) if path.exists() else default


def manifest(block):
    m = load(REPO / 'manifests' / 'blocks' / block / 'run.json')
    if not m:
        sys.exit(f'manifests/blocks/{block}/run.json not found')
    if sha((REPO / m['prompt']).read_bytes()) != m['prompt_sha256']:
        sys.exit('prompt bytes differ from the manifest hash')
    return m


class Block:
    def __init__(self, block, blocks):
        self.id, self.m = block, manifest(block)
        self.root = pathlib.Path(blocks) / block
        self.work = self.root / 'pipeline'
        self.task_dir = REPO / self.m['task_dir']
        self.number = self.task_dir.name

    def router_dir(self, router):
        return ob.out_dir(self.root.parent, self.id, router)

    def arms(self):
        """(router, arm, label, arm record from the runner, raw response path) for every dispatched arm."""
        for router in self.m['routers']:
            run = load(self.router_dir(router) / 'block.json')
            if not run:
                continue
            if run['prompt_sha256'] != self.m['prompt_sha256']:
                sys.exit(f'{router}: dispatched prompt hash differs from the manifest')
            for arm, a in run['arms'].items():
                raw = next((self.router_dir(router) / 'responses').glob(f'{arm}.*.raw'))
                yield router, arm, f'{router}-{arm}', a, raw, run

    def prs(self):
        path = self.work / 'prs.txt'
        return {l.split()[0]: dict(zip(('cand', 'sha', 'pr'), l.split()[1:4])) for l in (path.read_text().splitlines() if path.exists() else []) if l.strip()}


# ---------------------------------------------------------------- extract

def extract_one(label, raw_path, out, prefix, base_tree):
    """Same rule as every earlier block: first ```diff block, every path production code, git apply --recount on the base."""
    out.mkdir(parents=True, exist_ok=True)
    result = {'label': label}

    def done(status, **kw):
        result.update(status=status, **kw)
        (out / f'{label}.json').write_text(json.dumps(result, indent=2))
        return result
    try:
        j = json.loads(pathlib.Path(raw_path).read_bytes())
        content = (j.get('choices') or [{}])[0].get('message', {}).get('content')
    except Exception as e:
        return done('unreadable_response', detail=repr(e)[:200])
    if not content:
        return done('empty_response')
    m = re.search(r'^```diff\s*\n(.*?)^\s*```', content, re.DOTALL | re.MULTILINE)
    if not m:
        return done('no_diff_block')
    diff = m.group(1).strip('\n') + '\n'
    (out / f'{label}.diff').write_text(diff)
    paths = set(re.findall(r'^(?:---|\+\+\+) (?:a/|b/)?(\S+)', diff, re.M)) - {'/dev/null'}
    paths |= {p for pair in re.findall(r'^diff --git a/(\S+) b/(\S+)', diff, re.M) for p in pair}
    bad = sorted(p for p in paths if not p.startswith(prefix) or '/tests/' in p or '/testing/' in p or p.split('/')[-1].startswith('test_'))
    if bad or not paths:
        return done('non_production_paths', paths=sorted(paths), bad=bad)
    tmp = pathlib.Path(tempfile.mkdtemp())
    shutil.copytree(base_tree, tmp, dirs_exist_ok=True)
    subprocess.run(['git', 'init', '-q'], cwd=tmp)
    r = subprocess.run(['git', 'apply', '--recount', str((out / f'{label}.diff').resolve())], cwd=tmp, capture_output=True, text=True)
    shutil.rmtree(tmp)
    if r.returncode:
        return done('apply_failed', paths=sorted(paths), git_apply_stderr=r.stderr[-1500:])
    return done('applicable', paths=sorted(paths))


def base_tree(b):
    """The pinned production files, taken from the review baseline branch."""
    dest = b.work / 'base'
    if not dest.exists():
        dest.mkdir(parents=True)
        ref = 'origin/' + b.m['review']['baseline']
        subprocess.run(['git', 'fetch', '-q', 'origin', b.m['review']['baseline']], cwd=REPO, check=True)
        tar = subprocess.run(['git', 'archive', ref, b.m['production_prefix'].rstrip('/')], cwd=REPO, capture_output=True, check=True)
        subprocess.run(['tar', '-x', '-C', str(dest)], input=tar.stdout, check=True)
    return dest


def extract(b, a):
    tree = base_tree(b)
    for router, arm, label, entry, raw, _ in b.arms():
        r = extract_one(label, raw, b.work / 'patches', b.m['production_prefix'], tree) if entry['http_status'] == 200 else {'status': 'not extracted: no HTTP 200'}
        print(label, r['status'], r.get('paths', ''))


def error_status(http_status, body):
    """Record status for an arm without HTTP 200: the code, then why if the response says (524 is Cloudflare's origin timeout)."""
    if not http_status:
        return 'No response (timeout or network error); not graded'
    err = body.get('error') if isinstance(body.get('error'), dict) else {}
    reason = 'timeout' if http_status == 524 else str(err.get('code') or '')
    return f'HTTP {http_status} {reason}'.rstrip()


# ---------------------------------------------------------------- grade

def grade(b, a):
    spec = load(b.task_dir / 'grader-spec.json')
    if spec and not all(sha((b.task_dir / f).read_bytes()) == h for f, h in spec.items()):
        sys.exit('a grader file differs from grader-spec.json: nothing graded')
    tasks = b.work / 'tasks' / b.number
    tasks.mkdir(parents=True, exist_ok=True)
    for name in ('test.patch', 'required-tests.json', 'grader-image.txt', 'base.txt'):
        shutil.copy(b.task_dir / name, tasks / name)
    shutil.copy(b.task_dir / 'grade_docker.sh', b.work / 'grade_docker.sh')
    for router, arm, label, entry, raw, _ in b.arms():
        patch = load(b.work / 'patches' / f'{label}.json', {})
        if patch.get('status') != 'applicable':
            print(label, 'not graded:', patch.get('status') or 'not extracted')
            continue
        if (b.work / 'grades' / b.number / f'{label}.json').exists() and not a.again:
            print(label, 'already graded')
            continue
        done = subprocess.run(['bash', str(b.work / 'grade_docker.sh'), b.number, label, str(b.work / 'patches' / f'{label}.diff')],
                              capture_output=True, text=True)
        print(label, (done.stdout.strip().splitlines() or [done.stderr.strip()[-200:]])[-1])


# ---------------------------------------------------------------- review PRs

def rules_problem(expected_sha256, baseline_rules):
    """Why review PRs must not be opened yet, or None. The baseline's .greptile/config.json must match run.json's review.config_sha256 (METHODOLOGY.md section 7)."""
    if not expected_sha256:
        return 'run.json has no review.config_sha256: set review.tier and config_sha256, then run rules-baseline (METHODOLOGY.md section 7)'
    if baseline_rules is None:
        return 'the baseline branch has no .greptile/config.json'
    got = hashlib.sha256(baseline_rules).hexdigest()
    return None if got == expected_sha256 else f'the baseline rules file has SHA-256 {got}, not {expected_sha256}'


BAND_TIER = {'easy': 'base', 'medium': 'base', 'hard': 'plus'}  # METHODOLOGY.md section 7


def is_license(path):
    return '/' not in path and 'LICENSE' in path.upper()


def blind_problem(paths, prefix):
    """Why a review baseline is not blind (METHODOLOGY.md section 7), or None. It may hold only .greptile/config.json,
    top-level license files and the task's production files under the production prefix: no README, workflow or
    other file that could tell the reviewer about the study."""
    paths = list(paths)
    extra = sorted(p for p in paths if p != '.greptile/config.json' and not is_license(p) and not p.startswith(prefix))
    if extra:
        return 'the review baseline is not blind; it holds files outside the task: ' + ', '.join(extra)
    if not any(p.startswith(prefix) for p in paths):
        return 'the review baseline holds no production file under ' + prefix
    return None


def tree_paths(ref, repo=None):
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', ref], cwd=repo or REPO, check=True, capture_output=True, text=True).stdout
    return out.split()


def build_blind(source_ref, name, prefix, rules, repo=None, remote='origin'):
    """Push `name` as a single parentless commit holding only the license files and production files of `source_ref`
    plus `rules` as .greptile/config.json. Nothing else from the source, its history included, comes along.
    Returns the new commit's SHA."""
    repo = repo or REPO
    run = lambda *args, env=None, inp=None: subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True, text=True,
                                                         env=env, input=inp).stdout.strip()
    keep = [p for p in tree_paths(source_ref, repo) if is_license(p) or p.startswith(prefix)]
    problem = blind_problem(keep + ['.greptile/config.json'], prefix)
    if problem:
        sys.exit(problem)
    index = pathlib.Path(tempfile.mkdtemp()) / 'index'
    env = {**os.environ, 'GIT_INDEX_FILE': str(index)}
    run('read-tree', '--empty', env=env)
    for path in keep:
        mode, _, blob = run('ls-tree', source_ref, '--', path).split('\t')[0].split()
        run('update-index', '--add', '--cacheinfo', f'{mode},{blob},{path}', env=env)
    blob = run('hash-object', '-w', '--stdin', inp=rules.decode())
    run('update-index', '--add', '--cacheinfo', f'100644,{blob},.greptile/config.json', env=env)
    tree = run('write-tree', env=env)
    sha = run('commit-tree', tree, '-m', 'Review baseline', env=env)
    run('push', '-q', remote, f'{sha}:refs/heads/{name}')
    shutil.rmtree(index.parent)
    return sha


def blind_name(b):
    return 'baseline-v2/' + b.m['review']['baseline'].split('/', 1)[1]


def ensure_blind(b, name, source, tier):
    """Create `name` from `source` if it does not exist on origin; check an existing one. Never rewrites a branch."""
    rules = (REPO / 'manifests' / 'review' / 'rules' / f'{tier}.json').read_bytes()
    exists = subprocess.run(['git', 'ls-remote', '--exit-code', 'origin', f'refs/heads/{name}'], cwd=REPO, capture_output=True).returncode == 0
    if exists:
        subprocess.run(['git', 'fetch', '-q', 'origin', name], cwd=REPO, check=True)
        got = subprocess.run(['git', 'show', f'origin/{name}:.greptile/config.json'], cwd=REPO, capture_output=True)
        problem = blind_problem(tree_paths(f'origin/{name}'), b.m['production_prefix']) or \
            rules_problem(hashlib.sha256(rules).hexdigest(), got.stdout if got.returncode == 0 else None)
        print(name, 'exists;', problem or f'blind, rules/{tier}.json')
        return
    subprocess.run(['git', 'fetch', '-q', 'origin', source], cwd=REPO, check=True)
    sha = build_blind('origin/' + source, name, b.m['production_prefix'], rules)
    print(name, 'created from', source, 'at', sha, f'with rules/{tier}.json', hashlib.sha256(rules).hexdigest())


def rules_baseline(b, a):
    """Create review.baseline (baseline-v2/<task>, blind) from baseline-v1/<task> or baseline/<task>, with
    .greptile/config.json copied from manifests/review/rules/<review.tier>.json, and check review.config_sha256.
    Older baselines are never changed, because old review PRs still target them; new baseline-v1 branches are refused."""
    rv = b.m['review']
    new, tier = rv['baseline'], rv.get('tier')
    if not new.startswith('baseline-v2/') or tier not in ('base', 'plus', 'apex'):
        sys.exit("run.json review.baseline must be baseline-v2/<task> (blind, METHODOLOGY v1.2) and review.tier one of base, plus, apex")
    rules = (REPO / 'manifests' / 'review' / 'rules' / f'{tier}.json').read_bytes()
    if rv.get('config_sha256') != hashlib.sha256(rules).hexdigest():
        sys.exit(f"review.config_sha256 must be {hashlib.sha256(rules).hexdigest()} (manifests/review/rules/{tier}.json)")
    slug = new.split('/', 1)[1]
    v1 = subprocess.run(['git', 'ls-remote', '--exit-code', 'origin', f'refs/heads/baseline-v1/{slug}'], cwd=REPO, capture_output=True).returncode == 0
    ensure_blind(b, new, f'baseline-v1/{slug}' if v1 else f'baseline/{slug}', tier)


def blind_baseline(b, a):
    """Build baseline-v2/<task> for a block that ran on an older baseline, at its column's tier (review.tier, else the
    band's: METHODOLOGY section 7). run.json is not changed: a later review of the block names the new branch itself."""
    rv = b.m['review']
    ensure_blind(b, blind_name(b), rv['baseline'], rv.get('tier') or BAND_TIER[b.m['difficulty']])


TIER_CREDITS = {'base': 1, 'plus': 3, 'apex': 10}


def review_budget_problem(approval, tier, reviews):
    """Greptile reviews need a credit figure the user named (METHODOLOGY.md section 8). None if `reviews` reviews at `tier` fit it."""
    if not isinstance(approval, dict) or not str(approval.get('source') or '').strip():
        return 'no Greptile approval recorded: put {"credits": N, "source": "<who approved, when, their words>"} in the review approval, from the user'
    credits = approval.get('credits')
    if not isinstance(credits, int) or credits < 0:
        return 'the Greptile approval has no whole-number credits figure'
    need = reviews * TIER_CREDITS.get(tier, 10)
    return None if need <= credits else f'{reviews} review(s) at {tier} need {need} credits; the user approved {credits}'


def review_prs(b, a):
    rv, prs = b.m['review'], b.prs()
    if rv.get('reviewed') is False:
        sys.exit('this block is tests only (review.reviewed false): no review PRs')
    todo = [(label, b.work / 'patches' / f'{label}.diff') for _, _, label, _, _, _ in b.arms()
            if load(b.work / 'patches' / f'{label}.json', {}).get('status') == 'applicable' and label not in prs]
    if not todo:
        print('no applicable patch without a PR')
        return
    budget = review_budget_problem(rv.get('approval'), rv.get('tier'), len(prs) + len(todo))
    if budget:
        sys.exit(budget)
    wt = pathlib.Path(tempfile.mkdtemp()) / 'cand'
    git = lambda *args, cwd=wt: subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(['git', 'fetch', '-q', 'origin', rv['baseline']], cwd=REPO, check=True)
    rules = subprocess.run(['git', 'show', f"origin/{rv['baseline']}:.greptile/config.json"], cwd=REPO, capture_output=True)
    problem = rules_problem(rv.get('config_sha256'), rules.stdout if rules.returncode == 0 else None) or \
        blind_problem(tree_paths('origin/' + rv['baseline']), b.m['production_prefix'])
    if problem:
        sys.exit(problem)
    git('worktree', 'add', '-q', '--detach', str(wt), 'origin/' + rv['baseline'], cwd=REPO)
    try:
        for label, diff in todo:
            cand = 'cand-' + secrets.token_hex(4)  # says nothing about the venue or the setting
            git('checkout', '-q', '--detach', 'origin/' + rv['baseline'])
            git('checkout', '-q', '-b', f'review/{cand}')
            git('apply', '--recount', str(diff.resolve()))
            git('add', b.m['production_prefix'].rstrip('/'))
            git('commit', '-q', '-m', rv['commit_message'])  # the same message for every candidate, so the review stays blind
            git('push', '-q', 'origin', f'review/{cand}')
            url = subprocess.run(['gh', 'pr', 'create', '--repo', GH, '--base', rv['baseline'], '--head', f'review/{cand}',
                                  '--title', f"{rv['title']} · {cand}", '--body-file', str(REPO / rv['body_file'])],
                                 check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1]
            with (b.work / 'prs.txt').open('a') as f:
                f.write(f"{label} {cand} {git('rev-parse', 'HEAD')} {url}\n")
            print(label, '->', url)
    finally:
        subprocess.run(['git', 'worktree', 'remove', '--force', str(wt)], cwd=REPO)


def needs_request(reviews, comments, sha):
    """True if Greptile has not reviewed the candidate commit and no '@greptileai' request is newer than its last review."""
    if any('greptile' in r['user']['login'] and r['commit_id'] == sha for r in reviews):
        return False
    last = max((r.get('submitted_at') or '' for r in reviews if 'greptile' in r['user']['login']), default='')
    return not any('@greptileai' in (c.get('body') or '') and c['created_at'] > last for c in comments)


def request_reviews(b, a):
    """Re-ask Greptile on PRs it skipped (for example while the account had no credits). The comment names nothing about the candidate."""
    gh = lambda path: json.loads(subprocess.check_output(['gh', 'api', f'repos/{GH}/{path}']))
    budget = review_budget_problem(b.m['review'].get('approval'), b.m['review'].get('tier'), 2 * len(b.prs()))
    if budget:  # a re-request may be a second paid review of the same PR, so count every PR twice
        sys.exit(budget)
    for label, p in b.prs().items():
        n = p['pr'].rsplit('/', 1)[1]
        if needs_request(gh(f'pulls/{n}/reviews'), gh(f'issues/{n}/comments'), p['sha']):
            subprocess.run(['gh', 'pr', 'comment', n, '--repo', GH, '--body', '@greptileai review'], check=True, capture_output=True)
            print(label, 'requested', p['pr'])
        else:
            print(label, 'already reviewed or requested')


def reviews(b, a):
    gh = lambda path: json.loads(subprocess.check_output(['gh', 'api', f'repos/{GH}/{path}']))
    out = {}
    for label, p in b.prs().items():
        n = p['pr'].rsplit('/', 1)[1]
        pr = gh(f'pulls/{n}')
        if pr['head']['sha'] != p['sha']:
            sys.exit(f"{label}: PR head {pr['head']['sha']} is not the candidate commit")
        rv = next((r for r in reversed(gh(f'pulls/{n}/reviews')) if 'greptile' in r['user']['login'] and r['commit_id'] == p['sha']), None)
        desc = pr.get('body') or ''
        lrc = re.search(r'Last reviewed commit:.*?/commit/([0-9a-f]{40})', desc)
        on_head = bool(lrc and lrc.group(1) == p['sha'])
        body = ((rv or {}).get('body') or '') + '\n' + (desc if on_head else '')
        m = re.search(r'greptile_confidence_score:(\d)', body) or re.search(r'Confidence Score:\s*(\d)/5', body)
        comments = [c for c in gh(f'pulls/{n}/comments') if 'greptile' in c['user']['login'] and c.get('commit_id') == p['sha']]
        tier = re.search(r'Review tier: ([a-z]+)', body)
        out[label] = {'pr': p['pr'], 'reviewed_commit': p['sha'] if m and (rv or on_head) else None, 'confidence_out_of_5': int(m.group(1)) if m else None,
                      'tier': (tier.group(1) if tier else 'base') if m else None,  # Base reviews carry no tier badge (calibration 02)
                      'review_status': (rv or {}).get('state'), 'submitted_at': (rv or {}).get('submitted_at'),
                      'findings': [{'path': c['path'], 'line': c.get('line'), 'body': c['body'][:400]} for c in comments]}
        print(label, out[label]['confidence_out_of_5'], len(comments), 'findings')
    (b.work / 'reviews.json').write_text(json.dumps(out, indent=2))
    missing = [l for l, v in out.items() if v['confidence_out_of_5'] is None]
    print(f'{len(out) - len(missing)}/{len(out)} scored' + (f'; waiting on {", ".join(missing)}' if missing else ''))


# ---------------------------------------------------------------- records

def stage(meta, name):
    return next((s.get('data') for s in (meta or {}).get('pipeline') or [] if s.get('name') == name), None) or {}


def observed(router, a, j):
    """What the venue reported for one arm: model, provider, tokens, bill. Missing stays None."""
    g = (a.get('generation_record') or {}).get('data') or {}
    u = j.get('usage') or {}
    ptd, ctd = u.get('prompt_tokens_details') or {}, u.get('completion_tokens_details') or {}
    transport = ob.ROUTERS[router]['transport']
    if transport == 'architect':
        ex = j.get('exchange') or {}
        eu, ch = ex.get('usage') or {}, ex.get('charge') or {}
        settled = a.get('exchange_charge_usd')
        return {'model': j.get('model') or (ex.get('addressing') or {}).get('served_model'), 'provider': ex.get('provider_slug'),
                'input_tokens': eu.get('prompt_tokens', u.get('prompt_tokens')), 'output_tokens': eu.get('completion_tokens', u.get('completion_tokens')),
                'reasoning_tokens': eu.get('reasoning_tokens', ctd.get('reasoning_tokens')), 'cached_tokens': eu.get('cached_tokens', ptd.get('cached_tokens')),
                'settled_usd': settled, 'bill_basis': None, 'request_id': a.get('session_id'), 'finish_reason': ex.get('finish_reason'),
                'fees_usd': ch.get('fee_usd') if settled is not None else None, 'credits_usd': ch.get('credits_usd') if settled is not None else None}
    if transport == 'cloudflare':
        route, log = a.get('gateway_routing') or {}, a.get('gateway_log') or {}
        settled = log.get('cost')
        return {'model': route.get('routed_model') or log.get('model'), 'provider': log.get('provider'),
                'input_tokens': u.get('prompt_tokens') if u.get('prompt_tokens') is not None else log.get('tokens_in'),
                'output_tokens': u.get('completion_tokens') if u.get('completion_tokens') is not None else log.get('tokens_out'),
                'reasoning_tokens': ctd.get('reasoning_tokens'), 'cached_tokens': ptd.get('cached_tokens'), 'settled_usd': settled,
                'bill_basis': 'Cloudflare gateway log cost, which Cloudflare calls an estimate from token counts; not an invoice line' if settled is not None else None,
                'request_id': route.get('request_id') or route.get('log_id'), 'finish_reason': ((j.get('choices') or [{}])[0].get('finish_reason') if j else None),
                'fees_usd': None, 'credits_usd': None}
    settled, basis = g.get('total_cost'), None
    if settled is None and u.get('cost') is not None:
        settled, basis = u['cost'], 'response usage.cost; the generation record was not available'
    return {'model': g.get('model') or j.get('model'), 'provider': g.get('provider_name') or j.get('provider'),
            'input_tokens': g.get('native_tokens_prompt'), 'output_tokens': g.get('native_tokens_completion'),
            'reasoning_tokens': g.get('native_tokens_reasoning'), 'cached_tokens': g.get('native_tokens_cached'), 'settled_usd': settled,
            'bill_basis': basis, 'request_id': a.get('generation_id'),
            'finish_reason': g.get('finish_reason') or ((j.get('choices') or [{}])[0].get('finish_reason') if j else None),
            'fees_usd': None, 'credits_usd': None}


def records(b, a):
    m, out = b.m, pathlib.Path(a.out)
    spec = load(b.task_dir / 'grader-spec.json')
    tests_sha = m.get('tests_sha256') or sha(json.dumps(spec, indent=1).encode())
    if spec and m.get('tests_sha256') and sha(json.dumps(spec, indent=1).encode()) != m['tests_sha256']:
        sys.exit('grader spec differs from the manifest tests_sha256')
    nreq = len(load(b.task_dir / 'required-tests.json'))
    prs, revs = b.prs(), load(b.work / 'reviews.json', {})
    for router, arm, label, a_, raw_path, run in b.arms():
        spec_r = ob.ROUTERS[router]
        raw = raw_path.read_bytes()
        if sha(raw) != a_['raw_sha256']:
            sys.exit(f'{label}: raw response differs from the hash recorded at dispatch')
        try:
            j = json.loads(raw)
            assert isinstance(j, dict)
        except Exception:
            j = {}
        o = observed(router, a_, j)
        g = (a_.get('generation_record') or {}).get('data') or {}
        meta = j.get('openrouter_metadata') or {}
        jev, par = stage(meta, 'jev-router'), stage(meta, 'pareto-router')
        ex = j.get('exchange') or {}
        route = a_.get('gateway_routing') or {}
        log = a_.get('gateway_log') or {}
        u = j.get('usage') or {}
        chosen = next((c for c in jev.get('candidates') or [] if c.get('model') == o['model']), {})
        pa = load(b.work / 'patches' / f'{label}.json', {})
        gr = load(b.work / 'grades' / b.number / f'{label}.json')
        applied = bool(gr) and gr.get('candidate_apply') == 'ok'
        if a_['http_status'] != 200:
            status = error_status(a_['http_status'], j)
        else:
            status = STATUS.get(pa.get('status'), pa.get('status') or 'Not extracted')
        rv, pr = revs.get(label, {}), prs.get(label, {})
        slug = FILE_SLUG.get(router, router)
        ev = f'{b.id}-{slug}-{arm}'
        E = out / 'evidence' / ev
        E.mkdir(parents=True, exist_ok=True)
        rj = json.loads(json.dumps(j))
        for ch in rj.get('choices') or []:
            for k in ('reasoning', 'reasoning_details', 'reasoning_content'):
                (ch.get('message') or {}).pop(k, None)
        settlement = {'settled_at': ex.get('settled_at')} if ex.get('settled_at') else None
        receipt = {'label': label, 'batch': b.id, 'replicate': m['replicate'], 'router': router, 'venue': spec_r['venue'],
                   'request_id': o['request_id'], 'http_status': a_['http_status'], 'dispatch_utc': a_['dispatch_utc'], 't_end_utc': a_['t_end_utc'],
                   'client_wall_s': a_['wall_s'], 'session_id': a_.get('session_id'), 'generation_id': a_.get('generation_id'),
                   'request_settings': {'model': a_['request_body_sans_prompt'].get('model'), 'exchange': a_['request_body_sans_prompt'].get('exchange')},
                   'request_body_sans_prompt': a_['request_body_sans_prompt'], 'request_headers_extra': a_['request_headers_extra'],
                   'controls_sent': run['controls'],
                   'block': {k: run.get(k) for k in ('arm_order', 'arm_order_seed', 'arm_order_rule', 'approved_usd', 'probe_usd', 'created_utc',
                                                     'credits_before', 'key_usage_delta_usd', 'exposure', 'stopped')},
                   'quote_at_dispatch': {k: a_.get(k) for k in QUOTE_KEYS}, 'response_headers': a_['headers'],
                   'response_sans_reasoning': rj if j else None, 'raw_response_sha256': a_['raw_sha256'], 'response_body_lost': not j,
                   'generation_record': a_.get('generation_record'), 'gateway_routing': a_.get('gateway_routing'), 'gateway_log': a_.get('gateway_log'),
                   'exchange': ex or None, 'charge': ex.get('charge'), 'timing': ex.get('timing'), 'settlement': settlement,
                   'extraction': pa or None, 'grade': gr}
        (E / 'receipt.json').write_text(json.dumps(receipt, indent=2))
        if (b.work / 'grades' / b.number / f'{label}.log').exists():
            shutil.copy(b.work / 'grades' / b.number / f'{label}.log', E / 'tests.log')
        panel = next((c for c in a_.get('other_pre_captures') or [] if c.get('role') == 'router_candidates'), None)
        credits = run.get('credits_before') or {}
        setting = spec_r['setting']
        excluded = ((ex.get('routing') or {}).get('eligibility') or {}).get('excluded') or []
        tok_out, reasoning = o['output_tokens'], o['reasoning_tokens']
        rec = {
            'batch': b.id, 'task': m['task'], 'repository': m['repository'], 'difficulty': m['difficulty'], 'replicate': m['replicate'],
            'venue': spec_r['venue'], 'policy': arm, 'model': o['model'], 'provider': o['provider'], 'hardware': None,
            'base_commit': m['base_commit'], 'prompt_sha256': m['prompt_sha256'], 'tests_sha256': tests_sha, 'grader_image': m['grader_image'],
            'request_id': o['request_id'] or f'no-response:{a_.get("session_id") or label}', 'receipt_url': f'{BR}/evidence/{ev}/receipt.json',
            'requested_effort': None, 'effective_effort': chosen.get('effort'), 'reasoning_budget': None, 'output_limit': None, 'effective_output_limit': None,
            'input_tokens': o['input_tokens'], 'output_tokens': tok_out, 'reasoning_tokens': reasoning, 'cached_tokens': o['cached_tokens'],
            'quote_input_per_m': None, 'quote_output_per_m': None, 'settled_usd': o['settled_usd'], 'latency_s': a_['wall_s'], 'status': status,
            'tests_passed': gr['tests_passed'] if applied else None, 'tests_required': nreq, 'test_exit': gr.get('test_exit') if applied else None,
            'greptile_score': rv.get('confidence_out_of_5'), 'greptile_tier': rv.get('tier'), 'greptile_status': 'not reviewed' if (m.get('review') or {}).get('reviewed') is False else None, 'reviewed_commit': rv.get('reviewed_commit'), 'pr_url': pr.get('pr'), 'patch_commit': pr.get('sha'),
            'protocol_version': '2', 'router': router, 'requested_endpoint': a_['request_body_sans_prompt'].get('model'), 'router_setting_name': setting,
            'router_setting_value': (a_['request_body_sans_prompt'].get('plugins') or [{}])[0].get(setting) if setting else None,
            'echoed_tier': par.get('tier_actual') if router == 'pareto-code' else jev.get('cost_tier') if setting == 'cost_tier' else None,
            'router_strategy': meta.get('strategy'), 'router_reason': jev.get('reason') or route.get('routing_reason'),
            'router_tier_requested': par.get('tier_requested'), 'router_fallback_models': par.get('fallback_models'),
            'router_routing_decision_id': route.get('routing_decision_id'), 'gateway_log_id': route.get('log_id'), 'bill_basis': o['bill_basis'],
            'model_revision': ((g.get('provider_responses') or [{}])[-1]).get('model_permaslug') or (o['model'] if spec_r['transport'] == 'openrouter' else None),
            'deployment': ((g.get('provider_responses') or [{}])[-1]).get('endpoint_id'), 'quote_timestamp': None,
            'cache_write_tokens': (u.get('prompt_tokens_details') or {}).get('cache_write_tokens'),
            'visible_output_tokens': (tok_out - reasoning) if tok_out is not None and reasoning is not None else None,
            'finish_reason': o['finish_reason'], 'provider_filters': None,
            'eligible_models': [c.get('model') for c in jev.get('selection_probabilities') or []] or None,
            'reasoning_budget_accepted': None, 'hard_budget_usd': a_.get('buyer_cap_usd'), 'fees_usd': o['fees_usd'], 'credits_usd': o['credits_usd'],
            'first_token_s': (g['latency'] / 1000) if g.get('latency') is not None else None,
            'patch_url': f"{pr['pr']}/files" if pr.get('pr') else None, 'test_log_url': f'{BR}/evidence/{ev}/tests.log' if gr else None,
            'review_url': pr.get('pr'), 'native_finish_reason': g.get('native_finish_reason'), 'openrouter_request_id': g.get('request_id'),
            'session_id': a_.get('session_id'), 'cost_tier_requested': arm if setting == 'cost_tier' else None,
            'cost_tier_accepted': (jev.get('cost_tier') == (AUTO_CODE_ECHO[arm] if router == 'auto-code' else arm)) if setting == 'cost_tier' and jev else None,
            'router_policy_version': jev.get('version'), 'router_pool_model_count': jev.get('pool_model_count'),
            'router_selection_probabilities': jev.get('selection_probabilities'), 'router_estimated_output_tokens': jev.get('estimated_output_tokens'),
            'router_provider_rule': jev.get('provider_rule'),
            'generation_time_s': (g['generation_time'] / 1000) if g.get('generation_time') is not None else None,
            'response_usage_cost_usd': u.get('cost'), 'gateway_log_tokens': {k: log.get(k) for k in ('tokens_in', 'tokens_out')} if log else None,
            'service_tier': j.get('service_tier'), 'candidate_id': pr.get('cand'),
            'job_id': ex.get('job_id'), 'billing_status': ex.get('status') or ('unknown: no receipt' if spec_r['transport'] == 'architect' else None),
            'cap_exclusions': sum(e.get('count', 1) for e in excluded if e.get('reason') == 'cap_exceeds_buyer_cap') if ex else None,
            'account_restrictions': ({'key_limit_usd': 250, 'credit_balance_before_usd': round(credits['total_credits'] - credits['total_usage'], 9),
                                      'allowed_data_regions': ['global']} if 'total_credits' in credits else None),
            'first_attempt': True, 'synthetic': False, 'experiment_id': b.id, 'quote_capture_run_id': a_.get('quote_capture_run_id'),
            'quote_manifest': a_.get('quote_manifest'), 'quote_manifest_sha256': a_.get('quote_manifest_sha256'),
            'quote_panel_capture_run_id': panel and panel['run_id'], 'quote_panel_capture_age_at_dispatch_s': panel and panel['age_at_dispatch_s'],
            'dispatch_utc': a_['dispatch_utc'], 'dispatch_time_source': a_['dispatch_time_source'],
            'quote_age_at_dispatch_s': a_.get('quote_age_at_dispatch_s'), 'quote_evidence_at_dispatch': a_.get('quote_evidence_at_dispatch'),
            'arm_order_position': run['arm_order'].index(arm) + 1}
        (out / f'{b.id}-{slug}-{arm}.json').write_text(json.dumps(rec, indent=2) + '\n')
        print(f"{router:16} {arm:9} {str(rec['model'])[:36]:36} {rec['status'][:22]:22} tests {rec['tests_passed']} greptile {rec['greptile_score']} "
              f"${'unknown' if rec['settled_usd'] is None else rec['settled_usd']}")
    print(f'then: python3 scripts/quote_link.py join --scheduled ~/cxy-collector-data/history --batches {b.id}')


def status(b, a):
    prs, revs = b.prs(), load(b.work / 'reviews.json', {})
    for router, arm, label, entry, raw, _ in b.arms():
        usd, source = ob.arm_bill(entry)
        gr = load(b.work / 'grades' / b.number / f'{label}.json', {})
        print(f"{label:24} http {entry['http_status']} {load(b.work / 'patches' / f'{label}.json', {}).get('status', 'not extracted'):20} "
              f"tests {gr.get('tests_passed', '-')}/{gr.get('tests_required', '-')} pr {prs.get(label, {}).get('pr', '-').rsplit('/', 1)[-1]} "
              f"greptile {revs.get(label, {}).get('confidence_out_of_5', '-')} ${'unknown' if usd is None else usd}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=('extract', 'grade', 'rules-baseline', 'blind-baseline', 'review-prs', 'request-reviews', 'reviews', 'records', 'status'))
    p.add_argument('--block', required=True)
    p.add_argument('--blocks', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    p.add_argument('--out', default=str(REPO / 'results' / 'phase2'))
    p.add_argument('--again', action='store_true', help='grade: regrade arms that already have a grade')
    a = p.parse_args(argv)
    b = Block(a.block, a.blocks)
    {'extract': extract, 'grade': grade, 'rules-baseline': rules_baseline, 'blind-baseline': blind_baseline, 'review-prs': review_prs, 'request-reviews': request_reviews, 'reviews': reviews, 'records': records, 'status': status}[a.command](b, a)


if __name__ == '__main__':
    main()
