"""One coordinated, quote-linked native Auto Code block.

Two steps, so Codex and Claude share one pre-dispatch quote context:

  capture   ask the Cloudflare Worker collector for one experiment capture
            (cxy-collector/worker/capture_experiment.py, run locally), mirror it
            into results/phase2/quotes/captures, record it in the block's quote
            ledger, and check this machine's clock against the Worker's HTTP
            Date header. Public quote GETs only; no spend. The retired Mac mini
            path (--host <ssh alias>) is kept only to reproduce old blocks.

  dispatch  one fresh Auto Code request per tier, in an order randomised before
            any request. Before each arm it re-reads the ledger, measures the
            quote age at that arm's dispatch and records it. A stale or missing
            capture never blocks the treatment: the arm is dispatched and its
            quote evidence is labelled stale or missing. No retries, repairs,
            output limits, reasoning hints, price or provider filters.

  python3 scripts/openrouter_block.py capture --experiment-id astropy14365-native-02 --model google/gemini-4-neon ...
  python3 scripts/openrouter_block.py dispatch --experiment-id astropy14365-native-02 --replicate 2 --task astropy14365 \
      --prompt ../run-phase2-astropy/prompts/14365.prompt.txt --prompt-sha256 <hex> --approved-usd 1.00 [--dry-run]

Without --dry-run, dispatch spends money. --approved-usd is the agreed exposure
for these three arms and the stop condition checked between arms; an Auto Code
tier is not a spending cap, so one arm can overshoot it.
"""
import argparse
import hashlib
import json
import os
import pathlib
import random
import secrets
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
QUOTES = REPO / 'results' / 'phase2' / 'quotes'
CAPTURES = QUOTES / 'captures'
sys.path.insert(0, str(HERE))
import quote_link  # noqa: E402

TIERS = ('low', 'medium', 'high')
MAX_QUOTE_AGE_S = 300  # pre-registered: half the longest Architect ask validity seen (597 s)


def now():
    return datetime.now(timezone.utc)


def iso(t):
    return t.isoformat(timespec='milliseconds')


def clock_offset(host):
    """Collector clock minus this machine's clock, from one SSH round trip."""
    t0 = time.time()
    out = subprocess.run(['ssh', '-o', 'BatchMode=yes', host, 'python3 -c "import time; print(repr(time.time()))"'],
                         capture_output=True, text=True, timeout=60)
    t1 = time.time()
    if out.returncode:
        return {'host': host, 'offset_s': None, 'error': out.stderr.strip()[:200]}
    remote = float(out.stdout.strip())
    return {'host': host, 'offset_s': round(remote - (t0 + t1) / 2, 3), 'round_trip_s': round(t1 - t0, 3),
            'measured_utc': iso(now())}


WORKER_CLIENT = REPO.parents[1] / 'cxy-collector' / 'worker' / 'capture_experiment.py'


def worker_clock_offset():
    """Worker (Cloudflare) clock minus this machine's clock, from the HTTP Date header: 1 s resolution."""
    import email.utils
    import urllib.request
    sys.path.insert(0, str(WORKER_CLIENT.parent))
    import capture_experiment  # noqa: E402
    url, _ = capture_experiment.settings()
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url + '/', method='HEAD'), timeout=30) as r:
            date = r.headers.get('Date')
    except urllib.error.HTTPError as e:  # an auth error still carries the server's Date
        date = e.headers.get('Date')
    except Exception as e:
        return {'host': 'cloudflare-worker', 'offset_s': None, 'error': repr(e)[:200]}
    t1 = time.time()
    remote = email.utils.parsedate_to_datetime(date).timestamp()
    # The header truncates to whole seconds, so the true offset lies in [raw, raw + 1).
    raw = remote - (t0 + t1) / 2
    return {'host': 'cloudflare-worker', 'offset_s': 0.0 if -1.5 < raw < 1.0 else round(raw + 0.5, 3),
            'header_offset_raw_s': round(raw, 3), 'resolution_s': 1, 'round_trip_s': round(t1 - t0, 3),
            'measured_utc': iso(now())}


def ledger_path(experiment_id):
    return QUOTES / f'{experiment_id}.json'


def pre_capture(experiment_id, role=None, before=None):
    """The block's pre-dispatch capture: for a role, or the newest one completed before `before` (collector clock)."""
    path = ledger_path(experiment_id)
    if not path.exists():
        return None, None
    ledger = json.loads(path.read_text())
    pre = [c for c in ledger['captures'] if c['phase'] == 'pre']
    if role:
        pre = [c for c in pre if c.get('role') == role]
    if before is not None:
        pre = [c for c in pre if not c.get('completed_utc') or quote_link.ts(c['completed_utc']).timestamp() <= before]
    pre.sort(key=lambda c: c.get('completed_utc') or '')
    return ledger, (pre[-1] if pre else None)


def capture(a):
    ledger, existing = pre_capture(a.experiment_id, role=a.role)
    if existing:
        sys.exit(f'{a.experiment_id} already has a {a.role} pre capture ({existing["run_id"]}, exit {existing["exit_code"]}). '
                 'Do not substitute another.')
    worker = a.host == 'worker'
    offset = worker_clock_offset() if worker else clock_offset(a.host)
    cmd = ([sys.executable, str(WORKER_CLIENT)] if worker else ['ssh', '-o', 'BatchMode=yes', a.host, a.capture_cmd])
    cmd += ['--experiment-id', a.experiment_id, '--phase', 'pre']
    for m in a.model:
        cmd += ['--model', m]
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    summary = (done.stdout.strip().splitlines() or [''])[-1]
    parsed = json.loads(summary) if summary.startswith('{') else {}
    attach = ['--experiment-id', a.experiment_id, '--phase', 'pre', '--exit-code', str(done.returncode)]
    if parsed.get('manifest'):
        src = pathlib.Path(parsed['manifest']).parent
        dest = CAPTURES / 'experiments' / a.experiment_id
        dest.mkdir(parents=True, exist_ok=True)
        source = str(src) if worker else f'{a.host}:{src}'
        subprocess.run(['rsync', '-a', source, str(dest) + '/'], check=True, timeout=300)
        attach += ['--manifest-copy', str(dest / src.name / 'manifest.json')]
    if summary.startswith('{'):
        attach += ['--summary', summary]
    quote_link.main(['attach', *attach])
    path = ledger_path(a.experiment_id)
    ledger = json.loads(path.read_text())
    ledger['captures'][-1].update(role=a.role, clock_offset=offset)
    ledger.update(collector_host=a.host, clock_offset=offset, max_quote_age_s=MAX_QUOTE_AGE_S,
                  dispatch_rule='Each arm records its own dispatch_utc (client clock immediately before the request) '
                                'and its quote age against this capture. Age above max_quote_age_s, or no capture, '
                                'labels that arm\'s quote evidence stale or missing; the arm is still dispatched.')
    path.write_text(json.dumps(ledger, indent=2) + '\n')
    print(json.dumps({'exit_code': done.returncode, 'stderr': done.stderr.strip()[-300:], 'ledger': str(path),
                      'clock_offset': offset}))
    if done.returncode not in (0, 3):
        sys.exit(f'capture exit {done.returncode}: recorded. Arms may still dispatch with quote evidence marked missing.')


def freshness(experiment_id, dispatch):
    """Quote evidence state at this dispatch instant, from the shared ledger."""
    ledger, _ = pre_capture(experiment_id)
    offset = ((ledger or {}).get('clock_offset') or {}).get('offset_s') or 0.0
    ledger, pre = pre_capture(experiment_id, before=dispatch.timestamp() + offset)
    if not pre or not pre.get('manifest'):
        return {'quote_capture_run_id': pre and pre.get('run_id'), 'quote_manifest': None, 'quote_manifest_sha256': None,
                'quote_age_at_dispatch_s': None, 'quote_evidence_at_dispatch': 'missing: no pre-dispatch manifest'}
    completed = quote_link.ts(pre['completed_utc']).timestamp()
    # Capture times are collector-clock; convert this dispatch instant to the collector clock first.
    age = round(dispatch.timestamp() + offset - completed, 1)
    limit = ledger.get('max_quote_age_s', MAX_QUOTE_AGE_S)
    state = ('missing: capture completed after dispatch' if age < 0 else
             'fresh' if age <= limit else f'stale: {age:.0f} s old, over {limit} s')
    if not pre.get('capture_complete') and state == 'fresh':
        state = 'fresh but incomplete capture'
    return {'quote_capture_run_id': pre['run_id'], 'quote_capture_role': pre.get('role'), 'quote_manifest': pre['manifest'],
            'quote_manifest_sha256': pre['manifest_sha256'], 'quote_age_at_dispatch_s': age,
            'clock_offset_s': offset, 'quote_evidence_at_dispatch': state}


def dispatch(a):
    prompt = pathlib.Path(a.prompt).read_bytes()
    if hashlib.sha256(prompt).hexdigest() != a.prompt_sha256:
        sys.exit('prompt hash mismatch: nothing dispatched')
    out = pathlib.Path(a.out) / a.experiment_id
    (out / 'responses').mkdir(parents=True, exist_ok=True)
    block_path = out / 'block.json'
    if block_path.exists() and not a.dry_run:
        sys.exit(f'{block_path} exists: this block was already started. Use a new replicate and experiment ID.')

    seed = a.seed if a.seed is not None else secrets.randbelow(2 ** 31)
    order = list(TIERS)
    random.Random(seed).shuffle(order)
    block = {'experiment_id': a.experiment_id, 'task': a.task, 'replicate': a.replicate, 'prompt_sha256': a.prompt_sha256,
             'approved_usd': a.approved_usd, 'arm_order': order, 'arm_order_seed': seed,
             'controls': 'model=openrouter/auto-code, messages, session_id, plugins[auto-router].cost_tier only',
             'created_utc': iso(now()), 'quote_at_plan': freshness(a.experiment_id, now()), 'arms': {}}
    print(json.dumps({'plan': block}, indent=2))
    from or_client import post, get
    status, raw = get('/credits')
    block['credits_before'] = json.loads(raw).get('data') if status == 200 else {'http_status': status}
    if a.dry_run:
        print(json.dumps({'credits_before': block['credits_before']}))
        print('dry run: no request sent')
        return
    block_path.write_text(json.dumps(block, indent=2))

    usage0 = json.loads(get('/key')[1])['data']['usage']
    for tier in order:
        spent = json.loads(get('/key')[1])['data']['usage'] - usage0
        if spent >= a.approved_usd:
            block['stopped'] = f'approved exposure reached before {tier}: ${spent:.6f}'
            break
        try:  # a second session cannot claim the same cell
            claim = os.open(out / f'{tier}.claim', os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            sys.exit(f'{tier} already claimed; not dispatching it again')
        session_id = f'orp2-{a.experiment_id}-{tier}-' + secrets.token_hex(6)
        os.write(claim, session_id.encode())
        os.close(claim)
        body = {'model': 'openrouter/auto-code', 'messages': [{'role': 'user', 'content': prompt.decode('utf-8')}],
                'session_id': session_id, 'plugins': [{'id': 'auto-router', 'cost_tier': tier}]}
        t = now()
        quote = freshness(a.experiment_id, t)
        r = post('/chat/completions', body, headers={'X-OpenRouter-Metadata': 'enabled'}, timeout=3600)
        with open(out / 'responses' / f'{tier}.{session_id}.raw', 'xb') as f:  # unique name, written once
            f.write(r['raw'])
        try:
            gid = json.loads(r['raw']).get('id')
        except Exception:
            gid = None
        gen = None
        for _ in range(60 if gid else 0):
            s, g = get(f'/generation?id={gid}')
            if s == 200:
                gen = json.loads(g)
                break
            time.sleep(5)
        block['arms'][tier] = {'experiment_id': a.experiment_id, **quote, 'dispatch_utc': iso(t),
                               'dispatch_time_source': 'runner_clock_before_post', 'session_id': session_id,
                               'generation_id': gid, 'http_status': r['status'], 'wall_s': r['wall_s'], 't_end_utc': r['t_end'],
                               'raw_sha256': hashlib.sha256(r['raw']).hexdigest(), 'generation_record': gen,
                               'headers': {k: v for k, v in r['headers'].items() if k.lower() not in ('set-cookie', 'authorization')}}
        block_path.write_text(json.dumps(block, indent=2))
        print(json.dumps({'tier': tier, 'status': r['status'], 'generation': gid, 'quote': quote['quote_evidence_at_dispatch'],
                          'billed': ((gen or {}).get('data') or {}).get('total_cost')}))
    block['key_usage_delta_usd'] = json.loads(get('/key')[1])['data']['usage'] - usage0
    block_path.write_text(json.dumps(block, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='command', required=True)
    c = sub.add_parser('capture', help='one shared pre-dispatch quote capture for the block')
    c.add_argument('--experiment-id', required=True)
    c.add_argument('--model', action='append', default=[], help='exact OpenRouter catalog ID (max 8)')
    c.add_argument('--role', default='openrouter_dispatch', help='which arms this capture serves, e.g. openrouter_dispatch or block_dispatch')
    c.add_argument('--host', default='worker', help="'worker' (Cloudflare Worker client, default) or the SSH alias of a retired collector host")
    c.add_argument('--capture-cmd', default='cxy-collector/capture-experiment')
    c.set_defaults(run=capture)
    d = sub.add_parser('dispatch', help='the three Auto Code arms (paid unless --dry-run)')
    d.add_argument('--experiment-id', required=True)
    d.add_argument('--replicate', type=int, required=True)
    d.add_argument('--task', required=True)
    d.add_argument('--prompt', required=True)
    d.add_argument('--prompt-sha256', required=True)
    d.add_argument('--approved-usd', type=float, required=True)
    d.add_argument('--out', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    d.add_argument('--seed', type=int, default=None)
    d.add_argument('--dry-run', action='store_true', help='plan, freshness and credit check only; no paid request')
    d.set_defaults(run=dispatch)
    a = p.parse_args()
    a.run(a)


if __name__ == '__main__':
    main()
