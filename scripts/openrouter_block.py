"""One coordinated, quote-linked block of native router arms.

Three steps, so Codex and Claude share one pre-dispatch quote context:

  capture   ask the Cloudflare Worker collector for one experiment capture
            (cxy-collector/worker/capture_experiment.py, run locally), mirror it
            into results/phase2/quotes/captures, record it in the block's quote
            ledger, and check this machine's clock against the Worker's HTTP
            Date header. Public quote GETs only; no spend. The retired Mac mini
            path (--host <ssh alias>) is kept only to reproduce old blocks.

  dispatch  one fresh request per arm of one router (--router, default
            auto-code). The router's model slug, plugin id and plugin setting
            come from ROUTERS below. Arm order is randomised before any request,
            except where the router's definition fixes it. Before each arm it
            re-reads the ledger, measures the quote age at that arm's dispatch
            and records it. A stale or missing capture never blocks the
            treatment: the arm is dispatched and its quote evidence is labelled
            stale or missing. No retries, repairs, output limits, reasoning
            hints, price or provider filters.

  probe     one tiny request ("Reply with ok", 64-token limit) at a router's
            first arm setting, to check that the slug, plugin id and metadata
            fields are accepted before the block. Paid: its bill counts toward
            that router's approved exposure.

  python3 scripts/openrouter_block.py capture --experiment-id astropy14365-native-02 --model google/gemini-4-neon ...
  python3 scripts/openrouter_block.py dispatch --experiment-id astropy14365-native-02 --replicate 2 --task astropy14365 \
      --prompt ../run-phase2-astropy/prompts/14365.prompt.txt --prompt-sha256 <hex> --approved-usd 1.00 [--router pareto-code] [--dry-run]

Without --dry-run, dispatch spends money. --approved-usd is the agreed exposure
for this router's arms and the stop condition checked between arms; a router
setting is not a spending cap, so one arm can overshoot it. Exposure is summed
from each arm's own bill, so routers can run side by side on a shared key. An
arm whose bill is unknown is never counted as zero.
"""
import argparse
import hashlib
import json
import os
import pathlib
import random
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
QUOTES = REPO / 'results' / 'phase2' / 'quotes'
CAPTURES = QUOTES / 'captures'
sys.path.insert(0, str(HERE))
import quote_link  # noqa: E402

# One entry per router. `arms` maps the arm label (used in file names and records) to the value
# sent in the plugin setting; a router with no setting has one arm. `order` is 'shuffle' (randomised
# before any request) or 'fixed' (the listed order, when the vendor documents an order effect).
ROUTERS = {
    'auto-code': {'venue': 'OpenRouter Auto Code', 'transport': 'openrouter', 'model': 'openrouter/auto-code',
                  'plugin': 'auto-router', 'setting': 'cost_tier',
                  'arms': {'low': 'low', 'medium': 'medium', 'high': 'high'}, 'order': 'shuffle'},
    'jev-router': {'venue': 'TypeSafe Jev Router', 'transport': 'openrouter', 'model': 'typesafe/jev-router',
                   'plugin': 'jev-router', 'setting': 'cost_tier',
                   'arms': {'low': 'low', 'medium': 'medium', 'high': 'high'}, 'order': 'shuffle'},
    # min_coding_score picks a tier (< 0.33 low, 0.33 to < 0.66 medium, >= 0.66 high). Tiers are nested and a
    # session keeps its model while that model stays in the tier's shortlist, so arms run low, medium, high.
    'pareto-code': {'venue': 'OpenRouter Pareto Code', 'transport': 'openrouter', 'model': 'openrouter/pareto-code',
                    'plugin': 'pareto-router', 'setting': 'min_coding_score',
                    'arms': {'low': 0.2, 'medium': 0.5, 'high': 0.8}, 'order': 'fixed'},
    # No setting exists. Sent to the account's own AI Gateway, not to OpenRouter.
    'cloudflare-auto': {'venue': 'Cloudflare AI Gateway Auto', 'transport': 'cloudflare', 'model': 'cloudflare/auto',
                        'plugin': None, 'setting': None, 'arms': {'default': None}, 'order': 'fixed'},
    # Architect's native Auto policies. The policy is part of the model selector; the only other field is the buyer
    # cap, which the exchange enforces per request and which is approved per block (--arm-cap). As in earlier blocks
    # the four go out together, 250 ms apart in a seeded order: the caps already bound the spend, so there is no
    # between-arm stop to wait for, and public asks expire within minutes.
    'architect': {'venue': 'Architect', 'transport': 'architect', 'model': 'architect.auto', 'plugin': None, 'setting': None,
                  'arms': {'cheapest': None, 'economy': None, 'balanced': None, 'premium': None}, 'order': 'shuffle',
                  'stagger_s': 0.25},
}
PROBE_PROMPT = 'Reply with ok'
PROBE_MAX_TOKENS = 64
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
    # Other captures completed before this dispatch, e.g. a supplementary endpoint-panel capture. The collector
    # spaces captures five minutes apart, so these are older than the one above and are reported with their age.
    others = [{'run_id': c['run_id'], 'role': c.get('role'), 'manifest_sha256': c['manifest_sha256'], 'models': c.get('models'),
               'age_at_dispatch_s': round(dispatch.timestamp() + offset - quote_link.ts(c['completed_utc']).timestamp(), 1)}
              for c in ledger['captures'] if c['phase'] == 'pre' and c.get('manifest') and c.get('completed_utc')
              and c['run_id'] != pre['run_id'] and quote_link.ts(c['completed_utc']).timestamp() <= dispatch.timestamp() + offset]
    return {'quote_capture_run_id': pre['run_id'], 'quote_capture_role': pre.get('role'), 'quote_manifest': pre['manifest'],
            'quote_manifest_sha256': pre['manifest_sha256'], 'quote_age_at_dispatch_s': age,
            'clock_offset_s': offset, 'quote_evidence_at_dispatch': state, 'other_pre_captures': others}


def arm_order(router, seed):
    """Arm labels in dispatch order: the listed order when fixed, else shuffled by the seed."""
    order = list(ROUTERS[router]['arms'])
    if ROUTERS[router]['order'] == 'shuffle':
        random.Random(seed).shuffle(order)
    return order


def request_body(router, label, prompt, session_id, cap_usd=None):
    """The whole request body for one arm: model, messages, session ID and the router's one plugin setting."""
    r = ROUTERS[router]
    if r['transport'] == 'architect':  # key order and values as the earlier sender staged them
        if cap_usd is None:
            raise ValueError(f'Architect arm {label} needs an approved buyer cap')
        return {'model': f"{r['model']}:{label}", 'messages': [{'role': 'user', 'content': prompt}],
                'exchange': {'cap_usd': cap_usd, 'response_cache': False}}
    body = {'model': r['model'], 'messages': [{'role': 'user', 'content': prompt}]}
    if r['transport'] == 'openrouter':
        body['session_id'] = session_id
    if r['plugin']:
        body['plugins'] = [{'id': r['plugin'], r['setting']: r['arms'][label]}]
    return body


def request_headers(router):
    if ROUTERS[router]['transport'] == 'architect':
        return {'x-architect-explain': 'true', 'x-session-id': '<fresh per arm>'}
    if ROUTERS[router]['transport'] == 'cloudflare':
        return {'cf-aig-skip-cache': 'true'}  # a cached reply would be neither routed nor billed
    return {'X-OpenRouter-Metadata': 'enabled'}


def controls(router):
    r = ROUTERS[router]
    if r['transport'] == 'architect':
        return 'model=architect.auto:<policy>, messages, exchange.cap_usd, exchange.response_cache=false only'
    sent = 'model, messages' + (', session_id' if r['transport'] == 'openrouter' else '')
    return f"model={r['model']}, {sent}" + (f", plugins[{r['plugin']}].{r['setting']} only" if r['plugin'] else ' only; the router has no setting')


def new_session_id(experiment_id, router, label):
    # Auto Code keeps the format of earlier blocks; other routers name themselves.
    if ROUTERS[router]['transport'] == 'architect':
        return secrets.token_hex(16)  # the exchange's client ID: 32 hex characters, as uuid4().hex was
    scope = label if router == 'auto-code' else f'{router}-{label}'
    return f'orp2-{experiment_id}-{scope}-' + secrets.token_hex(6)


def out_dir(base, experiment_id, router):
    """Auto Code keeps the block folder of earlier blocks; every other router gets its own subfolder."""
    root = pathlib.Path(base) / experiment_id
    return root if router == 'auto-code' else root / router


def arm_bill(arm):
    """(USD, source) for one dispatched arm. USD is None when no bill is known; unknown is never zero."""
    gen = ((arm.get('generation_record') or {}).get('data') or {}).get('total_cost')
    if gen is not None:
        return float(gen), 'openrouter_generation_record'
    if arm.get('exchange_charge_usd') is not None:
        return float(arm['exchange_charge_usd']), 'architect_exchange_receipt'
    log = arm.get('gateway_log') or {}
    if log.get('cost') is not None:
        return float(log['cost']), 'cloudflare_gateway_log_estimate'
    if arm.get('response_usage_cost_usd') is not None:
        return float(arm['response_usage_cost_usd']), 'response_usage_cost'
    return None, None


def exposure(arms, key_usage_delta=None):
    """Spend so far for the stop rule. If any arm's bill is unknown, fall back to the larger of the known
    sum and the key's usage rise (which may include other traffic on a shared key, so it overstates)."""
    arms = list(arms)
    bills = [arm_bill(a)[0] for a in arms]
    known = sum(b for b in bills if b is not None)
    unknown = sum(b is None for b in bills)
    if not unknown:
        return {'usd': known, 'unknown_bills': 0, 'basis': 'sum of arm bills'}
    if all(a.get('buyer_cap_usd') is not None for a, b in zip(arms, bills) if b is None):
        # An unbilled Architect request (a timeout) can have settled for anything up to its buyer cap.
        held = sum(a['buyer_cap_usd'] for a, b in zip(arms, bills) if b is None)
        return {'usd': known + held, 'unknown_bills': unknown, 'basis': 'known arm bills plus the full buyer cap of each unbilled arm'}
    if key_usage_delta is None:
        return {'usd': None, 'unknown_bills': unknown, 'basis': 'unknown: an arm has no bill and no key usage is available'}
    return {'usd': max(known, key_usage_delta), 'unknown_bills': unknown,
            'basis': 'larger of known arm bills and key usage rise (an arm bill is unknown)'}


def header(headers, name):
    return next((v for k, v in (headers or {}).items() if k.lower() == name.lower()), None)


def send(router, body, timeout=3600, session_id=None):
    """POST one request and collect everything billed or routed about it. Never retried."""
    if ROUTERS[router]['transport'] == 'architect':
        import architect_client as ac
        r = ac.post_chat(body, session_id, timeout=min(timeout, 900))
        rcpt = ac.receipt(r['raw'])
        return r, {'request_id': rcpt.get('job_id') or session_id, 'exchange_job_id': rcpt.get('job_id'),
                   'exchange_charge_usd': ac.charge(rcpt), 'buyer_cap_usd': body['exchange']['cap_usd'],
                   'request_headers_extra': ac.headers(session_id)}
    if ROUTERS[router]['transport'] == 'cloudflare':
        import cf_gateway_client as cf
        r = cf.post_chat(body, headers=request_headers(router), timeout=timeout)
        route = cf.routing(r['headers'])
        log = None
        for _ in range(24 if route.get('log_id') else 0):  # the log entry is written after the response
            status, raw = cf.get_log(route['log_id'])
            if status == 200:
                log = cf.summarise_log(json.loads(raw))
                if log.get('cost') is not None:
                    break
            time.sleep(5)
        return r, {'gateway_routing': route, 'gateway_log': log, 'request_id': route.get('request_id') or route.get('log_id')}
    from or_client import post, get
    r = post('/chat/completions', body, headers=request_headers(router), timeout=timeout)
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
    return r, {'generation_id': gid, 'generation_record': gen, 'request_id': gid}


def arm_entry(router, label, body, r, extra, quote, t, session_id, experiment_id):
    try:
        parsed = json.loads(r['raw'])
    except Exception:
        parsed = {}
    usage = (parsed.get('usage') or {}) if isinstance(parsed, dict) else {}
    return {'experiment_id': experiment_id, 'router': router, 'router_model': ROUTERS[router]['model'],
            'venue': ROUTERS[router]['venue'], 'arm': label,
            'request_body_sans_prompt': {**body, 'messages': '[frozen prompt, sha256 in block]'},
            **quote, 'dispatch_utc': iso(t), 'dispatch_time_source': 'runner_clock_before_post', 'session_id': session_id,
            **{'request_headers_extra': request_headers(router), **extra},
            'http_status': r['status'], 'wall_s': r['wall_s'], 't_end_utc': r['t_end'],
            'raw_sha256': hashlib.sha256(r['raw']).hexdigest(), 'response_model': parsed.get('model') if isinstance(parsed, dict) else None,
            'response_usage_cost_usd': usage.get('cost'),
            'headers': {k: v for k, v in r['headers'].items() if k.lower() not in ('set-cookie', 'authorization', 'cf-aig-authorization')}}


def account_state(router):
    """Balance context before spending. Read-only."""
    if ROUTERS[router]['transport'] == 'architect':
        import architect_client as ac
        return {'architect': ac.describe(), 'note': 'No balance or ledger is read. The buyer cap in each body is the only spending guard the exchange applies.'}
    if ROUTERS[router]['transport'] == 'cloudflare':
        import cf_gateway_client as cf
        return {'cloudflare': cf.describe(), 'note': 'No balance endpoint is read; Unified Billing credits are checked by the account owner.'}
    from or_client import get
    status, raw = get('/credits')
    return json.loads(raw).get('data') if status == 200 else {'http_status': status}


def key_usage(router):
    if ROUTERS[router]['transport'] != 'openrouter':
        return None
    from or_client import get
    return json.loads(get('/key')[1])['data']['usage']


def probe(a):
    """One tiny paid request at the router's first arm setting. Checks identifiers only; not an experimental arm."""
    router = a.router
    out = out_dir(a.out, a.experiment_id, router)
    path = out / 'probe.json'
    if path.exists():
        sys.exit(f'{path} exists: this router was already probed for this block.')
    label = list(ROUTERS[router]['arms'])[0]
    session_id = f'orp2-{a.experiment_id}-{router}-probe-' + secrets.token_hex(6)
    body = {**request_body(router, label, PROBE_PROMPT, session_id), 'max_tokens': PROBE_MAX_TOKENS}
    plan = {'experiment_id': a.experiment_id, 'router': router, 'arm_setting_checked': label,
            'request_body': body, 'request_headers_extra': request_headers(router), 'created_utc': iso(now())}
    print(json.dumps({'probe_plan': plan}, indent=2))
    if a.dry_run:
        print('dry run: no request sent')
        return
    (out / 'responses').mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2))  # claims the probe before sending
    t = now()
    r, extra = send(router, body, timeout=600)
    with open(out / 'responses' / f'probe.{session_id}.raw', 'xb') as f:
        f.write(r['raw'])
    entry = arm_entry(router, 'probe', body, r, extra, {}, t, session_id, a.experiment_id)
    entry['request_body_sans_prompt'] = body
    usd, source = arm_bill(entry)
    try:
        meta = json.loads(r['raw']).get('openrouter_metadata') or {}
    except Exception:
        meta = {}
    plan.update(entry, bill_usd=usd, bill_source=source, metadata_strategy=meta.get('strategy'),
                metadata_stage_names=[s.get('name') for s in meta.get('pipeline') or []])
    path.write_text(json.dumps(plan, indent=2))
    print(json.dumps({'router': router, 'status': r['status'], 'served': plan.get('response_model') or (extra.get('gateway_routing') or {}).get('routed_model'),
                      'strategy': plan['metadata_strategy'], 'stages': plan['metadata_stage_names'],
                      'billed': usd if usd is not None else 'unknown'}))


def dispatch(a):
    router = a.router
    if a.quotes_dir:  # read the ledger another checkout wrote; this run never writes it
        global QUOTES
        QUOTES = pathlib.Path(a.quotes_dir).resolve()
    prompt = pathlib.Path(a.prompt).read_bytes()
    if hashlib.sha256(prompt).hexdigest() != a.prompt_sha256:
        sys.exit('prompt hash mismatch: nothing dispatched')
    out = out_dir(a.out, a.experiment_id, router)
    block_path = out / 'block.json'
    if block_path.exists() and not a.dry_run:
        sys.exit(f'{block_path} exists: this block was already started. Use a new replicate and experiment ID.')

    caps = dict((k, float(v)) for k, v in (c.split('=', 1) for c in (getattr(a, 'arm_cap', None) or [])))
    if ROUTERS[router]['transport'] == 'architect':
        if set(caps) != set(ROUTERS[router]['arms']):
            sys.exit('Architect needs one --arm-cap <policy>=<usd> for each of ' + ', '.join(ROUTERS[router]['arms']) + ': nothing dispatched')
        if sum(caps.values()) > a.approved_usd + 1e-9:
            sys.exit(f'buyer caps sum to ${sum(caps.values()):.2f}, over the approved ${a.approved_usd:.2f}: nothing dispatched')
    seed = a.seed if a.seed is not None else secrets.randbelow(2 ** 31)
    order = arm_order(router, seed)
    spent_before, probe_path = 0.0, out / 'probe.json'
    if probe_path.exists():  # a probe's bill counts toward this router's exposure
        spent_before = json.loads(probe_path.read_text()).get('bill_usd')
        if spent_before is None:
            sys.exit(f'{probe_path} has no known bill. Reconcile it before dispatching; an unknown charge is not zero.')
    block = {'experiment_id': a.experiment_id, 'task': a.task, 'replicate': a.replicate, 'prompt_sha256': a.prompt_sha256,
             'router': router, 'router_model': ROUTERS[router]['model'], 'venue': ROUTERS[router]['venue'],
             'approved_usd': a.approved_usd, 'probe_usd': spent_before, 'arm_order': order,
             'arm_order_seed': seed if ROUTERS[router]['order'] == 'shuffle' else None,
             'arm_order_rule': ROUTERS[router]['order'], 'controls': controls(router),
             'requests': {label: {**request_body(router, label, '', '<fresh per arm>', caps.get(label)), 'messages': '[frozen prompt]'} for label in order},
             'request_sha256': {label: hashlib.sha256(json.dumps(request_body(router, label, prompt.decode('utf-8'), '<fresh per arm>', caps.get(label))).encode()).hexdigest()
                                for label in order} if ROUTERS[router]['transport'] == 'architect' else None,
             'created_utc': iso(now()), 'quote_at_plan': freshness(a.experiment_id, now()), 'arms': {}}
    print(json.dumps({'plan': block}, indent=2))
    block['credits_before'] = account_state(router)
    if a.dry_run:
        print(json.dumps({'credits_before': block['credits_before']}))
        print('dry run: no request sent')
        return
    if (block['credits_before'].get('architect') or {}).get('configured') is False:
        sys.exit('Architect is not configured: ' + block['credits_before']['architect']['detail'] + '. Nothing dispatched.')
    if (block['credits_before'].get('cloudflare') or {}).get('configured') is False:
        sys.exit('Cloudflare AI Gateway is not configured: ' + block['credits_before']['cloudflare']['detail'] + '. Nothing dispatched.')
    (out / 'responses').mkdir(parents=True, exist_ok=True)
    block_path.write_text(json.dumps(block, indent=2))

    usage0 = key_usage(router)
    lock = threading.Lock()

    def run_arm(label):
        try:  # a second session cannot claim the same cell
            claim = os.open(out / f'{label}.claim', os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            sys.exit(f'{label} already claimed; not dispatching it again')
        session_id = new_session_id(a.experiment_id, router, label)
        os.write(claim, session_id.encode())
        os.close(claim)
        body = request_body(router, label, prompt.decode('utf-8'), session_id, caps.get(label))
        t = now()
        quote = freshness(a.experiment_id, t)
        r, extra = send(router, body, session_id=session_id)
        with open(out / 'responses' / f'{label}.{session_id}.raw', 'xb') as f:  # unique name, written once
            f.write(r['raw'])
        entry = arm_entry(router, label, body, r, extra, quote, t, session_id, a.experiment_id)
        with lock:
            block['arms'][label] = entry
            block_path.write_text(json.dumps(block, indent=2))
        usd, source = arm_bill(entry)
        print(json.dumps({'router': router, 'arm': label, 'status': r['status'], 'request': extra.get('request_id'),
                          'quote': quote['quote_evidence_at_dispatch'], 'billed': usd if usd is not None else 'unknown',
                          'bill_source': source}), flush=True)

    stagger = ROUTERS[router].get('stagger_s')
    if stagger is not None:  # all arms together; each request carries its own hard cap
        threads = []
        for label in order:
            threads.append(threading.Thread(target=run_arm, args=(label,)))
            threads[-1].start()
            time.sleep(stagger)
        for th in threads:
            th.join()
    else:
        for label in order:
            delta = None if usage0 is None else key_usage(router) - usage0
            spent = exposure(block['arms'].values(), delta)
            if spent['usd'] is None or spent['usd'] + spent_before >= a.approved_usd:
                block['stopped'] = (f"approved exposure reached or unverifiable before {label}: "
                                    f"{'unknown' if spent['usd'] is None else '$%.6f' % (spent['usd'] + spent_before)} ({spent['basis']})")
                break
            run_arm(label)
    if usage0 is not None:
        block['key_usage_delta_usd'] = key_usage(router) - usage0
    block['exposure'] = exposure(block['arms'].values(), block.get('key_usage_delta_usd'))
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
    d = sub.add_parser('dispatch', help="one router's arms (paid unless --dry-run)")
    d.add_argument('--router', choices=sorted(ROUTERS), default='auto-code', help='which router these arms go to (default: auto-code)')
    d.add_argument('--experiment-id', required=True)
    d.add_argument('--replicate', type=int, required=True)
    d.add_argument('--task', required=True)
    d.add_argument('--prompt', required=True)
    d.add_argument('--prompt-sha256', required=True)
    d.add_argument('--approved-usd', type=float, required=True)
    d.add_argument('--out', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    d.add_argument('--seed', type=int, default=None)
    d.add_argument('--arm-cap', action='append', help='Architect only: <policy>=<usd> buyer cap sent in that arm\'s body; one per policy')
    d.add_argument('--quotes-dir', help='folder holding the block\'s quote ledger, when the capture was recorded in another worktree')
    d.add_argument('--dry-run', action='store_true', help='plan, freshness and credit check only; no paid request')
    d.set_defaults(run=dispatch)
    pr = sub.add_parser('probe', help='one tiny request to check a router\'s identifiers (paid unless --dry-run)')
    pr.add_argument('--experiment-id', required=True)
    pr.add_argument('--router', choices=sorted(ROUTERS), required=True)
    pr.add_argument('--out', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    pr.add_argument('--dry-run', action='store_true', help='print the request only; nothing is sent')
    pr.set_defaults(run=probe)
    a = p.parse_args()
    a.run(a)


if __name__ == '__main__':
    main()
