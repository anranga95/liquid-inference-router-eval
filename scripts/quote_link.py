"""Link phase-two attempts to advertised quote evidence.

Quotes are list prices and expiring asks, never execution prices. This script
only reads them; the collector's capture-experiment command does the fetching.

  attach   record one capture-experiment result in the block's quote ledger
  join     write results/phase2/quotes/quote-join.csv and QUOTE-JOIN.md

A coordinated capture (experiment ID + capture run ID on the record) is used
when the record names one. Otherwise the newest scheduled-archive book received
before that attempt's dispatch is used and labelled as such: it is context from
the regular sample, not a quote captured for the block.
"""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from statistics import median
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'results' / 'phase2'
QUOTES = ROOT / 'quotes'
M = Decimal(1000000)
LINK_FIELDS = ('experiment_id', 'quote_capture_run_id', 'quote_manifest', 'quote_manifest_sha256',
               'dispatch_utc', 'dispatch_time_source')


def ts(value):
    if not value:
        return None
    value = value.replace('Z', '+00:00')
    if '.' in value:  # Liquid prints nanoseconds; Python 3.9 accepts at most microseconds.
        head, rest = value.split('.', 1)
        n = next((i for i, c in enumerate(rest) if not c.isdigit()), len(rest))
        value = head + '.' + rest[:n][:6].ljust(6, '0') + rest[n:]
    out = datetime.fromisoformat(value)
    return out if out.tzinfo else out.replace(tzinfo=timezone.utc)


def dec(value):
    return None if value is None else Decimal(str(value))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- attach

def attach(args):
    """Record a capture, including a busy or incomplete one, against a block."""
    summary = json.loads(args.summary) if args.summary else {}
    if args.exit_code == 75 or not summary.get('manifest'):
        entry = {'phase': args.phase, 'exit_code': args.exit_code, 'outcome': summary.get('outcome', 'no_manifest'),
                 'run_id': summary.get('run_id'), 'manifest': None, 'manifest_sha256': None, 'capture_complete': False,
                 'note': 'No manifest. Quote evidence for this phase is missing; do not substitute another capture.'}
    else:
        local = Path(args.manifest_copy or summary['manifest'])
        manifest = json.loads(local.read_text())
        if manifest['experiment_id'] != args.experiment_id or manifest['run_id'] != summary['run_id']:
            raise SystemExit('manifest does not belong to this experiment ID and run ID')
        entry = {'phase': manifest['phase'], 'exit_code': args.exit_code, 'outcome': summary.get('outcome'),
                 'run_id': manifest['run_id'], 'manifest': summary['manifest'], 'manifest_sha256': sha256(local),
                 'capture_complete': manifest['capture_complete'], 'requested_utc': manifest['requested_utc'],
                 'completed_utc': manifest['completed_utc'], 'models': manifest['models'],
                 'collector_code_sha256': manifest.get('collector_code_sha256'),
                 'feeds': [{k: f.get(k) for k in ('feed', 'outcome', 'received_utc', 'rows', 'file', 'sha256', 'error_kind', 'http_status')}
                           for f in manifest['feeds']]}
    path = QUOTES / f'{args.experiment_id}.json'
    ledger = json.loads(path.read_text()) if path.exists() else {
        'experiment_id': args.experiment_id, 'data_kind': 'advertised_quotes_not_execution', 'captures': []}
    if entry['run_id'] and any(c['run_id'] == entry['run_id'] for c in ledger['captures']):
        raise SystemExit('this capture run is already recorded')
    ledger['captures'].append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, indent=2) + '\n')
    print(json.dumps({'ledger': str(path), 'experiment_id': args.experiment_id, 'quote_capture_run_id': entry['run_id'],
                      'quote_manifest': entry['manifest'], 'quote_manifest_sha256': entry['manifest_sha256'],
                      'capture_complete': entry['capture_complete']}))


# ---------------------------------------------------------------- quote books

class Books:
    """Finds the newest book per feed received at or before a dispatch time."""

    def __init__(self, scheduled=None, collector_data=None):
        self.scheduled = Path(scheduled) if scheduled else None
        self.data = Path(collector_data) if collector_data else None
        self._cache = {}

    def load(self, path):
        if path not in self._cache:
            self._cache[path] = json.loads(gzip.decompress(Path(path).read_bytes()))
        return self._cache[path]

    def scheduled_book(self, feed, when):
        if not self.scheduled:
            return None
        best = None
        for day in (when - timedelta(days=1), when):
            folder = self.scheduled / day.strftime('%Y-%m-%d')
            for path in folder.glob(f'*-{feed}.json.gz'):
                if path.name.split('-', 1)[1] != feed + '.json.gz':
                    continue
                stamp = datetime.strptime(folder.name + path.name[:12], '%Y-%m-%d%H%M%S%f').replace(tzinfo=timezone.utc)
                if stamp <= when and (best is None or stamp > best[0]):
                    best = (stamp, path)
        if not best:
            return None
        doc = self.load(best[1])
        return {'received': ts(doc.get('received_utc')) or best[0], 'response': doc['response'], 'file': best[1].name}

    def manifest_book(self, manifest, feed):
        for row in manifest['feeds']:
            if row['feed'] == feed and row['outcome'] in ('saved', 'empty') and row.get('file'):
                path = self.data / row['file']
                if sha256(path) != row['sha256']:
                    raise SystemExit(f'book hash differs from manifest: {path}')
                doc = self.load(path)
                return {'received': ts(doc['received_utc']), 'response': doc['response'], 'file': row['file']}
        return None

    def manifest(self, experiment_id, run_id):
        if not self.data:
            return None, None
        path = self.data / 'experiments' / experiment_id / run_id / 'manifest.json'
        return (json.loads(path.read_text()), sha256(path)) if path.exists() else (None, None)


def per_m(per_token):
    return None if per_token in (None, '') else Decimal(str(per_token)) * M


def openrouter_quote(book, alias_id, served_id):
    for m in (book or {}).get('response', {}).get('data', []):
        if m['id'] == alias_id or (alias_id is None and ':' not in m['id'] and m.get('canonical_slug') == served_id):
            p = m['pricing']
            return {'id': m['id'], 'revision': m.get('canonical_slug'), 'in': per_m(p.get('prompt')), 'out': per_m(p.get('completion')),
                    'cache_read': per_m(p.get('input_cache_read'))}
    return None


def openrouter_endpoints(book, provider):
    """Every panel endpoint the provider lists: one provider can list flex, standard and priority tiers."""
    rows = ((book or {}).get('response', {}).get('data') or {}).get('endpoints') or []
    hits = [{'in': per_m(e['pricing'].get('prompt')), 'out': per_m(e['pricing'].get('completion')),
             'cache_read': per_m(e['pricing'].get('input_cache_read')), 'quantization': e.get('quantization'),
             'service_tier': e.get('service_tier'), 'tag': e.get('tag')} for e in rows if e.get('provider_name') == provider]
    return hits, len(rows)


def pick_endpoint(hits, bill, uncached, cached, output):
    """The served endpoint is the one whose list price reproduces the bill; otherwise it stays ambiguous."""
    if bill is not None:
        exact = [e for e in hits if (v := priced(e, uncached, cached, output)) is not None and abs(v - bill) <= max(bill * Decimal('0.005'), Decimal('0.000001'))]
        if len(exact) == 1:
            return exact[0], f"rate matches the {exact[0]['service_tier'] or 'standard'} tier ({exact[0]['tag']})"
        if len(exact) > 1:
            return exact[0], f'rate matches {len(exact)} endpoints of this provider'
    if len(hits) == 1:
        return hits[0], 'only endpoint of this provider; bill not reproduced'
    return None, f'{len(hits)} endpoints of this provider; none reproduces the bill' if hits else None


def vercel_quote(book, alias_id):
    for m in (book or {}).get('response', {}).get('data', []):
        if m['id'] == alias_id:
            p = m.get('pricing') or {}
            return {'id': m['id'], 'in': per_m(p.get('input')), 'out': per_m(p.get('output')),
                    'cache_read': per_m(p.get('input_cache_read')), 'varies_by_provider': bool(p.get('varies_by_provider'))}
    return None


def liquid_offers(book, model, when):
    out = []
    for o in (book or {}).get('response', []) if book else []:
        if o.get('model') != model or o.get('kind'):
            continue
        price = {p['billable']: Decimal(str(p['usd'])) for p in o.get('pricing', []) if p.get('unit') == 'mtok'}
        out.append({'in': price.get('input.text'), 'out': price.get('output.text', Decimal(0)), 'cache_read': price.get('cache.read'),
                    'region': o.get('region'), 'precision': o.get('precision'), 'valid_until': ts(o.get('valid_until')),
                    'live': bool(ts(o.get('valid_until')) and ts(o.get('valid_until')) > when)})
    return out


def priced(q, uncached, cached, output):
    """Usage valued at a list price. None if any needed rate is missing."""
    if not q or q.get('in') is None or q.get('out') is None or uncached is None or output is None:
        return None
    cache_rate = q.get('cache_read') if q.get('cache_read') is not None else q['in']
    return (uncached * q['in'] + (cached or 0) * cache_rate + output * q['out']) / M


# ---------------------------------------------------------------- attempts

def runner_rows():
    """Architect runner evidence (Codex): request-write time proxies and the offer book it saved just before sending."""
    rows = {}
    for path in sorted((ROOT.parent / 'reconciliation').glob('*/attempts.csv')):
        for r in csv.DictReader(path.open()):
            rows[r['request_id']] = {**r, '_dir': path.parent}
    return rows


RUNNER = None


def runner_for(record):
    global RUNNER
    if RUNNER is None:
        RUNNER = runner_rows()
    return RUNNER.get(record.get('request_id'))


def runner_book(books, runner):
    """The runner's own pre-dispatch Liquid book; its file time is when it was received."""
    if not runner or not runner.get('offer_book'):
        return None
    path = runner['_dir'] / runner['offer_book']
    if not path.exists():
        return None
    raw = gzip.decompress(path.read_bytes())
    if runner.get('quote_book_sha256') and hashlib.sha256(raw).hexdigest() != runner['quote_book_sha256']:
        raise SystemExit(f'runner book hash differs from the reconciliation CSV: {path}')
    if path not in books._cache:
        books._cache[path] = json.loads(raw)
    return {'received': ts(runner['book_file_time_utc']), 'response': books._cache[path], 'file': runner['offer_book']}


def receipt_for(record):
    marker = '/results/phase2/'
    url = record.get('receipt_url') or ''
    path = ROOT / url.split(marker, 1)[1] if marker in url else None
    return json.loads(path.read_text()) if path and path.exists() else {}


def dispatch_time(record, receipt):
    if record.get('dispatch_utc'):
        return ts(record['dispatch_utc']), record.get('dispatch_time_source') or 'runner_clock'
    runner = runner_for(record)
    if runner and runner.get('dispatch_proxy_utc'):
        return ts(runner['dispatch_proxy_utc']), 'architect_runner_request_file_write'
    if receipt.get('t_start_utc'):
        return ts(receipt['t_start_utc']), 'receipt_client_start_1s'
    settled = (receipt.get('settlement') or {}).get('settled_at')
    took = (receipt.get('timing') or {}).get('completion_ms')
    if settled and took is not None:
        # Settlement follows completion, so this is a latest-possible dispatch time.
        return ts(settled) - timedelta(milliseconds=took), 'derived_settled_at_minus_completion_ms'
    return None, None


def charges(record, receipt):
    """Cash settled, plus the bill before promotions/credits and its fee when itemised."""
    c = receipt.get('charge') or {}
    if 'supplier_usd' in c:
        return {'pre_adjustment': dec(c['supplier_usd']) + dec(c.get('fee_usd', 0)), 'fee': dec(c.get('fee_usd')),
                'promotion': dec(c.get('promotion_discount_usd', 0)), 'supplier': dec(c['supplier_usd']),
                'split_in': dec((c.get('split') or {}).get('input', {}).get('usd')),
                'split_in_tokens': (c.get('split') or {}).get('input', {}).get('tokens'),
                'split_out': dec((c.get('split') or {}).get('output', {}).get('usd')),
                'split_total': sum((dec(v.get('usd', 0)) for v in (c.get('split') or {}).values()), Decimal(0)),
                'cap_held': dec(c.get('cap_held_usd'))}
    settled = dec(record.get('settled_usd'))
    return {'pre_adjustment': settled, 'fee': None, 'promotion': None, 'supplier': None, 'split_in': None, 'split_out': None}


def solved(r):
    return r['test_exit'] == 0 and r['tests_passed'] == r['tests_required']


# What each Auto Code tier echoes in the response's model field when accepted.
OPENROUTER_ECHO = {'low': 'auto-code-low', 'medium': 'auto-code', 'high': 'auto-code-high'}

# Every venue a record may name, in report order. `book` is the captured price book that is the venue's own:
# Cloudflare bills at provider list price and publishes no book the collector captures.
VENUES = {
    'Architect': {'short': 'Architect', 'book': 'liquid'},
    'OpenRouter Auto Code': {'short': 'OpenRouter', 'book': 'openrouter', 'endpoint': 'openrouter/auto-code', 'setting': 'cost_tier'},
    'TypeSafe Jev Router': {'short': 'Jev Router', 'book': 'openrouter', 'endpoint': 'typesafe/jev-router', 'setting': 'cost_tier'},
    'OpenRouter Pareto Code': {'short': 'Pareto Code', 'book': 'openrouter', 'endpoint': 'openrouter/pareto-code', 'setting': 'min_coding_score'},
    'Cloudflare AI Gateway Auto': {'short': 'Cloudflare Auto', 'book': None, 'endpoint': 'cloudflare/auto', 'setting': None},
}
ARMS = ['cheapest', 'economy', 'balanced', 'premium', 'low', 'medium', 'high', 'default']


def requested_policy(record, receipt):
    if record['venue'] == 'Architect':
        return (receipt.get('request_settings') or {}).get('model') or f"architect.auto:{record['policy']}"
    venue = VENUES[record['venue']]
    endpoint = record.get('requested_endpoint') or venue['endpoint']
    if not venue['setting']:
        return f'{endpoint} (no setting)'
    value = record.get('router_setting_value')
    if value is None:
        value = record.get('cost_tier_requested') or record['policy']
    return f"{endpoint} {venue['setting']}={value}"


def policy_confirmation(record, receipt):
    """Requested is what was sent; confirmed only when a response says so."""
    if record['venue'] == 'Architect':
        if not receipt.get('request_id') or receipt.get('http_status') != 200:
            return 'requested only: no response'
        # Auto-scored policies put the policy they applied in exchange.addressing.auto; cheapest is matched by the
        # plain router (match_type "router") and carries no auto block.
        addressing = (receipt.get('exchange') or {}).get('addressing') or {}
        echo = (addressing.get('auto') or {}).get('policy')
        if echo is None:
            return 'requested only: receipt does not echo the policy'
        return f'confirmed: receipt echoed {echo}' if echo == record['policy'] else f'mismatch: receipt echoed {echo}'
    lost = 'lost' in (record.get('status') or '').lower()
    if record['venue'] == 'Cloudflare AI Gateway Auto':
        return 'no setting to confirm: the router takes none'
    echo = record.get('echoed_tier')
    if record['venue'] == 'OpenRouter Pareto Code':
        # The pareto-router metadata stage reports the tier it served (tier_actual); an empty tier is replaced by a neighbour.
        if echo is None:
            return 'requested only: response body lost' if lost else 'requested only: no echo'
        return f'confirmed: router served tier {echo}' if echo == record['policy'] else f'mismatch: router served tier {echo}'
    if echo is None:
        return 'requested only: response body lost' if lost else 'requested only: no echo'
    if record['venue'] == 'OpenRouter Auto Code':
        return f'confirmed: response echoed {echo}' if echo == OPENROUTER_ECHO.get(record['policy']) else f'mismatch: response echoed {echo}'
    # Jev Router documents no echo values, so only a literal echo of the requested tier confirms it.
    return f'confirmed: response echoed {echo}' if echo == record['policy'] else f'unverified: response echoed {echo}; no echo value is documented'


def join_one(record, books, aliases):
    receipt = receipt_for(record)
    when, source = dispatch_time(record, receipt)
    row = {k: record.get(k) for k in ('batch', 'task', 'difficulty', 'replicate', 'venue', 'policy', 'request_id', 'model', 'provider',
                                      'model_revision', 'input_tokens', 'cached_tokens', 'output_tokens', 'reasoning_tokens',
                                      'visible_output_tokens', 'finish_reason', 'latency_s', 'first_token_s', 'status',
                                      'tests_passed', 'tests_required', 'greptile_score', 'greptile_status', 'echoed_tier')}
    row.update(requested_policy=requested_policy(record, receipt), policy_confirmation=policy_confirmation(record, receipt),
               receipt_url=record.get('receipt_url'), test_log_url=record.get('test_log_url'),
               review_url=record.get('review_url') or (record.get('patch_url') or '').replace('/files', '') or None,
               reviewed_solve=reviewed_solve(record))
    row.update(attempt_kind='first_attempt', solved=solved(record), settled_usd=dec(record.get('settled_usd')),
               dispatch_utc=when.isoformat() if when else None, dispatch_time_source=source,
               experiment_id=record.get('experiment_id') or record['batch'], quote_capture_run_id=record.get('quote_capture_run_id'))
    ch = charges(record, receipt)
    row.update(billed_before_promotion_usd=ch['pre_adjustment'], fee_usd=ch['fee'], promotion_usd=ch['promotion'])
    notes = []
    if record.get('bill_basis'):
        notes.append(f"Bill basis: {record['bill_basis']}.")
    blank = dict.fromkeys(('quote_context', 'quote_manifest_sha256', 'quote_book', 'quote_received_utc', 'quote_age_s', 'quote_coverage',
                           'quote_freshness', 'quote_identity', 'model_match', 'provider_match', 'quote_valid_until', 'quote_expiry_at_dispatch',
                           'offers_listed', 'offers_unexpired_at_dispatch', 'quote_in_per_m', 'quote_out_per_m',
                           'quote_cache_read_per_m', 'quote_implied_usd', 'bill_minus_quote_usd',
                           'hypothetical_reprice_architect_low_usd', 'hypothetical_reprice_architect_high_usd',
                           'hypothetical_reprice_openrouter_usd', 'hypothetical_reprice_vercel_usd'))
    row.update(blank)
    if when is None:
        row['quote_context'] = 'none'
        notes.append('No dispatch time in the receipt, so no quote can be dated against this attempt.')
        row['notes'] = ' '.join(notes)
        return row

    manifest = digest = None
    if not record.get('quote_capture_run_id') and (QUOTES / f"{row['experiment_id']}.json").exists():
        role = 'architect_dispatch' if record['venue'] == 'Architect' else 'openrouter_dispatch'
        ledger = json.loads((QUOTES / f"{row['experiment_id']}.json").read_text())
        hit = next((c for c in ledger['captures'] if c.get('role') == role and c.get('manifest')), None)
        if hit:
            record = dict(record, quote_capture_run_id=hit['run_id'])
            row['quote_capture_run_id'] = hit['run_id']
            notes.append(f'Record names no capture; the block ledger\'s {role} capture was used.')
    if record.get('quote_capture_run_id'):
        manifest, digest = books.manifest(row['experiment_id'], record['quote_capture_run_id'])
        if manifest is None:
            notes.append('Record names a coordinated capture but its manifest was not available to this join.')
        elif record.get('quote_manifest_sha256') and record['quote_manifest_sha256'] != digest:
            raise SystemExit(f'manifest hash differs from the record: {record["request_id"]}')

    contexts = {}

    def book(feed):
        if manifest:
            found = books.manifest_book(manifest, feed)
            contexts[feed] = 'coordinated_capture'
            return found if found and found['received'] <= when else None
        found = books.scheduled_book(feed, when)
        contexts[feed] = 'scheduled_archive'
        if feed == 'liquid':
            own_book = runner_book(books, runner_for(record))
            if own_book and own_book['received'] <= when and (found is None or own_book['received'] > found['received']):
                contexts[feed] = 'architect_runner_preflight'
                return own_book
        return found

    row['quote_context'] = 'coordinated_capture' if manifest else 'scheduled_archive'
    row['quote_manifest_sha256'] = digest
    alias = next((a for a in aliases if record.get('model') in a['served_ids']), None)
    if record.get('model') and not alias:
        notes.append('Selected model has no checked alias entry; cross-venue list prices not looked up.')
    alias = alias or {}
    uncached = None if record.get('input_tokens') is None else record['input_tokens'] - (record.get('cached_tokens') or 0)
    cached, output = record.get('cached_tokens') or 0, record.get('output_tokens')
    liquid, catalog, vercel = book('liquid'), book('openrouter'), book('vercel')
    is_architect = record['venue'] == 'Architect'
    has_own_book = VENUES.get(record['venue'], {}).get('book', 'openrouter') is not None
    own = liquid if is_architect else catalog
    if manifest and own is None:
        notes.append('Coordinated capture was received after this dispatch or lacks this book; executable quote evidence missing.')
    row['quote_context'] = contexts.get('liquid' if is_architect else 'openrouter', row['quote_context'])
    if own:
        row.update(quote_book=own['file'], quote_received_utc=own['received'].isoformat(),
                   quote_age_s=round((when - own['received']).total_seconds(), 1))
    if manifest:
        ledger_file = QUOTES / f"{row['experiment_id']}.json"
        limit = json.loads(ledger_file.read_text()).get('max_quote_age_s') if ledger_file.exists() else None
        row['quote_freshness'] = ('missing' if own is None else f'unrated: no max age in ledger' if limit is None else
                                  'fresh' if row['quote_age_s'] <= limit else f'stale: over {limit} s')
    else:
        row['quote_freshness'] = 'scheduled archive: no pre-registered freshness limit'

    offers = liquid_offers(liquid, alias.get('liquid'), when) if alias.get('liquid') else []
    or_q = openrouter_quote(catalog, alias.get('openrouter'), None if is_architect else record.get('model'))
    v_q = vercel_quote(vercel, alias.get('vercel')) if alias.get('vercel') else None

    if record.get('model') is None:
        row['quote_coverage'] = 'no_model_reported'
        row.update(model_match='missing: no model reported', provider_match='missing: no provider reported',
                   quote_expiry_at_dispatch='missing: served model unknown')
        notes.append('A book preceded dispatch, but with no served model there is no applicable quote.')
    elif is_architect:
        row.update(offers_listed=len(offers), offers_unexpired_at_dispatch=sum(o['live'] for o in offers))
        row['quote_coverage'] = 'offers' if offers else 'model_not_in_book'
        match = None
        if ch['supplier'] is not None and abs(ch['split_total'] - ch['pre_adjustment']) > Decimal('0.00000001'):
            notes.append(f"Itemised split exceeds the charge by ${ch['split_total'] - ch['pre_adjustment']:.9f}"
                         + (f" (receipt cap_held_usd {ch['cap_held']})." if ch['cap_held'] is not None else '.'))
        if offers and ch['supplier'] and ch['split_in'] is not None and ch.get('split_in_tokens'):
            gross = (ch['supplier'] + ch['fee']) / ch['supplier']
            real_in = ch['split_in'] / gross / ch['split_in_tokens'] * M
            real_out = ch['split_out'] / gross / output * M if output else None
            def close(a, b):
                return a is not None and b is not None and abs(a - b) <= max(abs(b) * Decimal('0.005'), Decimal('0.0005'))
            hits = [o for o in offers if close(o['in'], real_in) and (real_out is None or output < 50 or close(o['out'], real_out))]
            match = (sorted(hits, key=lambda o: not o['live']) or [None])[0]
            row['quote_identity'] = ('rate_matches_unexpired_offer' if match and match['live'] else
                                     'rate_matches_expired_offer' if match else 'no_listed_offer_at_billed_rate')
        elif offers:
            row['quote_identity'] = 'unchecked_no_itemised_bill'
        row['model_match'] = 'model name listed' if offers else 'model not in book'
        row['provider_match'] = 'unverifiable: public asks carry no supplier ID'
        if match:
            row.update(quote_in_per_m=match['in'], quote_out_per_m=match['out'], quote_cache_read_per_m=match['cache_read'],
                       quote_implied_usd=priced(match, uncached, cached, output),
                       quote_valid_until=match['valid_until'].isoformat() if match['valid_until'] else None,
                       quote_expiry_at_dispatch='unexpired' if match['live'] else 'expired before dispatch')
            row['model_match'] = 'model name and billed rate match a listed ask'
            if row['quote_implied_usd'] is not None:
                diff = row['bill_minus_quote_usd'] = ch['pre_adjustment'] - row['quote_implied_usd']
                if ch['fee'] is not None and Decimal(0) <= diff <= ch['fee'] + Decimal('0.000001'):
                    notes.append('Bill minus quote is the exchange fee plus rounding; the public ask excludes the fee.')
                else:
                    notes.append(f'Bill differs from the quote by ${diff:.9f}, which the exchange fee does not explain'
                                 + (f'; the receipt shows the charge held at cap_held_usd {ch["cap_held"]}.' if ch['cap_held'] is not None else '.'))
        elif offers:
            row['quote_expiry_at_dispatch'] = f"no matching ask; {sum(o['live'] for o in offers)} of {len(offers)} asks for the model unexpired"
            if ch['supplier'] and ch['split_in'] is not None and ch.get('split_in_tokens'):
                gross = (ch['supplier'] + ch['fee']) / ch['supplier']
                billed_in = ch['split_in'] / gross / ch['split_in_tokens'] * M
                near = min((o for o in offers if o['in']), key=lambda o: abs(o['in'] - billed_in), default=None)
                if near:
                    row['model_match'] = (f"model name listed; billed input {billed_in:.4g}/1M is "
                                          f"{(near['in'] - billed_in) / billed_in:+.1%} from the nearest ask ({near['in']:.4g}/1M)")
                    notes.append('Nearest ask differs from the billed rate by more than the 0.5% matching tolerance.')
        notes.append('Public offers carry no offer or supplier ID; identity is by model and rate only.')
    elif not has_own_book:
        row.update(quote_coverage='no_own_venue_book', quote_expiry_at_dispatch='no venue price book captured',
                   model_match='model name listed in the OpenRouter catalog' if or_q else 'model not in the OpenRouter catalog book',
                   provider_match='not applicable: no venue price book')
        notes.append('No price book of this venue is captured. The book shown is the OpenRouter catalog, used only for the '
                     'cross-venue repricing column; it is not this venue\'s quote.')
    else:
        feed = 'openrouter-' + (or_q['id'] if or_q else '').replace('/', '_')
        panel = book(feed) if or_q else None
        if or_q and panel is None and manifest and record.get('quote_panel_capture_run_id'):
            # The collector takes at most eight panels per capture, five minutes apart, so extra models sit in an earlier capture.
            extra, _ = books.manifest(row['experiment_id'], record['quote_panel_capture_run_id'])
            found = books.manifest_book(extra, feed) if extra else None
            if found and found['received'] <= when:
                panel = found
                panel_age = (when - found['received']).total_seconds()
                ledger_file = QUOTES / f"{row['experiment_id']}.json"
                limit = json.loads(ledger_file.read_text()).get('max_quote_age_s') if ledger_file.exists() else None
                notes.append(f"Endpoint panel comes from the supplementary capture {record['quote_panel_capture_run_id']}, received "
                             f"{panel_age:.0f} s before dispatch" + (f', over the {limit} s limit: stale.' if limit is not None and panel_age > limit else '.'))
        hits, listed = openrouter_endpoints(panel, record.get('provider')) if panel else ([], 0)
        endpoint, how = pick_endpoint(hits, row['settled_usd'], uncached, cached, output)
        q = endpoint or or_q
        row['quote_coverage'] = 'endpoint_panel' if endpoint else 'catalog_only' if or_q else 'model_not_in_book'
        if or_q:
            row['quote_identity'] = 'catalog_revision_equals_served' if or_q['revision'] == record.get('model') else 'catalog_revision_differs'
            row['model_match'] = 'served revision equals catalog slug' if or_q['revision'] == record.get('model') else 'catalog revision differs from served'
            row['quote_expiry_at_dispatch'] = 'list price; no expiry published'
            row['provider_match'] = (f"{record.get('provider')}: {how}" if endpoint else
                                     f"ambiguous: {how}" if hits else
                                     f"unobserved: {listed} panel endpoints, none named {record.get('provider')}" if panel else
                                     'unobserved: no endpoint panel for this model before dispatch')
            if not endpoint:
                notes.append('No endpoint panel for the selected model before dispatch; provider-level price is unobserved.')
        if q:
            row.update(quote_in_per_m=q['in'], quote_out_per_m=q['out'], quote_cache_read_per_m=q['cache_read'],
                       quote_implied_usd=priced(q, uncached, cached, output))
            if row['quote_implied_usd'] is not None and row['settled_usd'] is not None:
                row['bill_minus_quote_usd'] = row['settled_usd'] - row['quote_implied_usd']

    # Usage observed on one venue valued at another venue's list price. Not an execution.
    if uncached is not None and output is not None:
        if not is_architect and offers:
            values = [v for v in (priced(o, uncached, cached, output) for o in offers) if v is not None]
            if values:
                row.update(hypothetical_reprice_architect_low_usd=min(values), hypothetical_reprice_architect_high_usd=max(values))
        if is_architect or not has_own_book:
            row['hypothetical_reprice_openrouter_usd'] = priced(or_q, uncached, cached, output)
        row['hypothetical_reprice_vercel_usd'] = priced(v_q, uncached, cached, output)
    row['notes'] = ' '.join(notes)
    return row


# ---------------------------------------------------------------- reporting

def money(value, places=6):
    return '—' if value is None else f'${value:.{places}f}'


def total(values):
    return None if any(v is None for v in values) else sum(values, Decimal(0))


def summarise(rows, keys):
    out = {}
    for r in rows:
        out.setdefault(tuple(r[k] for k in keys), []).append(r)
    lines = []
    for key, group in out.items():
        wins = sum(r['solved'] for r in group)
        reviewed = sum(r['reviewed_solve'] is True for r in group)
        pending = sum(r['reviewed_solve'] is None for r in group)
        settled = total([r['settled_usd'] for r in group])
        known = sum((r['settled_usd'] for r in group if r['settled_usd'] is not None), Decimal(0))
        unknown = sum(r['settled_usd'] is None for r in group)
        before = total([r['billed_before_promotion_usd'] for r in group])
        reasoning = [r['reasoning_tokens'] for r in group]
        reasoning_known = sum(v for v in reasoning if v is not None)
        reasoning_unknown = sum(v is None for v in reasoning)

        def per(value, n, unresolved):
            if unresolved:
                return 'unresolved: unknown charge'
            return 'undefined: 0 solves' if not n else money(value / n)
        lines.append((*key, len(group), f'{wins}/{len(group)}', f'{reviewed}/{len(group)}' + (f' + {pending} awaiting review' if pending else ''),
                      money(settled) if settled is not None else f'unresolved: ≥ {money(known)} + {unknown} unknown',
                      per(settled, wins, settled is None),
                      money(before) if before is not None else f'unresolved: {unknown} unknown',
                      per(before, wins, before is None),
                      'unreported' if reasoning_unknown == len(group) else f"{reasoning_known:,}" + (f' + {reasoning_unknown} unreported' if reasoning_unknown else ''),
                      ('undefined: 0 solves' if not wins else 'unreported' if reasoning_unknown == len(group)
                       else f'{reasoning_known / wins:,.0f}' + (' (lower bound)' if reasoning_unknown else ''))))
    return lines


def table(header, lines):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    return '\n'.join(out + ['| ' + ' | '.join(str(c) for c in line) + ' |' for line in lines])


def age(seconds):
    return '—' if seconds is None else f'{seconds / 60:.1f} min'


def link(label, url):
    return f'[{label}]({url})' if url else None


def test_result(r):
    if r['tests_passed'] is not None:
        return f"{r['tests_passed']}/{r['tests_required']}" + (' solved' if r['solved'] else ' unsolved')
    status = r['status'] or 'unknown'
    if 'lost' in status.lower():
        return f"ungraded: response lost (0/{r['tests_required']} run)"
    return f"not run: {status} (0/{r['tests_required']})"


def reviewed_solve(record):
    """True or False once Greptile has scored a test solve; None while a test solve still has no score (pending, not a failure).
    False in a tests-only block (greptile_status 'not reviewed'): nothing is pending there."""
    if not solved(record) or record.get('greptile_status') == 'not reviewed':
        return False
    score = record.get('greptile_score')
    return None if score is None else score == 5


def awaiting(rows):
    n = sum(r['reviewed_solve'] is None for r in rows)
    return f', and {n} test solves awaiting a Greptile score' if n else ''


def greptile(r):
    if r.get('greptile_status') == 'not reviewed':
        return 'not reviewed (tests-only block)'
    if r['greptile_score'] is not None:
        return f"{r['greptile_score']}/5"
    if r['reviewed_solve'] is None:
        return 'awaiting review: no Greptile score yet'
    return 'not graded' if 'lost' in (r['status'] or '').lower() else 'no reviewable patch'


def quote_cells(r):
    if r['quote_context'] == 'none':
        return ('missing: no receipt, so no dispatch time', '—', '—', '—')
    source = f"{r['quote_context']} · {r['quote_coverage']}<br>`{r['quote_book'] or 'no book'}`<br>{r['quote_freshness']}"
    if r['quote_in_per_m'] is not None:
        source += f"<br>{r['quote_in_per_m']:.4g} / {r['quote_out_per_m']:.4g} per 1M"
    expiry = r['quote_expiry_at_dispatch'] or '—'
    if r['quote_valid_until']:
        expiry += f"<br>valid until {r['quote_valid_until'][11:19]}Z"
    if r['offers_listed'] is not None and 'asks for the model' not in expiry:
        expiry += f"<br>{r['offers_unexpired_at_dispatch']} of {r['offers_listed']} asks for the model unexpired"
    return (source, age(r['quote_age_s']), expiry, f"model: {r['model_match'] or '—'}<br>provider: {r['provider_match'] or '—'}")


def spend_ledger(rows):
    lines = []
    for venue in VENUES:
        group = [r for r in rows if r['venue'] == venue]
        if not group and venue not in ('Architect', 'OpenRouter Auto Code'):
            continue
        known = sum((r['settled_usd'] for r in group if r['settled_usd'] is not None), Decimal(0))
        unknown = [r for r in group if r['settled_usd'] is None]
        before = sum((r['billed_before_promotion_usd'] for r in group if r['billed_before_promotion_usd'] is not None), Decimal(0))
        lines.append((f'{venue} first attempts', len(group), money(known, 9) + (f' + {len(unknown)} unknown' if unknown else ''),
                      money(before, 9) + (f' + {len(unknown)} unknown' if unknown else ''),
                      'counted' if not unknown else 'counted; ' + ', '.join(f"{r['batch'].split('-')[0]} {r['policy']}: {r['status']}, charge unknown" for r in unknown)))
    dup = ROOT / 'evidence' / 'duplicates' / 'reconciliation.json'
    if dup.exists():
        d = json.loads(dup.read_text())
        extra = [g for g in d['generations'] if not g['counted']]
        lines.append(('OpenRouter duplicate dispatches (second concurrent session)', len(extra), f"${d['duplicate_two_usd']}", f"${d['duplicate_two_usd']}",
                      'not first attempts; excluded from every rate and ratio above. [Receipts](evidence/duplicates/) · '
                      f"Astropy key usage rose ${d['key_usage_delta_usd']} = counted ${d['counted_six_usd']} + duplicates ${d['duplicate_two_usd']}"))
    cal = sorted((ROOT / 'calibration').glob('*.json'))
    if cal:
        recs = [json.loads(p.read_text()) for p in cal]
        lines.append(('Architect xarray $2-cap calibration', len(recs), money(sum((dec(r['settled_usd']) for r in recs), Decimal(0)), 9), '—',
                      'separate calibration before the native block; not first attempts. [Records](calibration/)'))
    return lines


def join(args):
    aliases = json.loads((QUOTES / 'model-aliases.json').read_text())['models']
    books = Books(args.scheduled, args.collector_data)
    records = [json.loads(p.read_text()) for p in sorted(ROOT.glob('*.json'))]
    records = [r for r in records if r.get('first_attempt', True) and not r.get('synthetic') and args.batches in r['batch']]
    order = {venue: i for i, venue in enumerate(VENUES)}
    arms = ARMS
    blocks = ['xarray4629', 'astropy14365', 'astropy14369']
    records.sort(key=lambda r: (blocks.index(r['batch'].split('-')[0]) if r['batch'].split('-')[0] in blocks else 9, r['batch'],
                                order[r['venue']], arms.index(r['policy'])))
    rows = [join_one(r, books, aliases) for r in records]
    QUOTES.mkdir(parents=True, exist_ok=True)
    tag = '' if args.batches == '-native-01' else '-' + args.batches.strip('-')
    with (QUOTES / f'quote-join{tag}.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k: ('' if v is None else v) for k, v in r.items()} for r in rows)

    short = {venue: spec['short'] for venue, spec in VENUES.items()}
    others = sorted({r['venue'] for r in rows} - {'Architect', 'OpenRouter Auto Code'}, key=list(VENUES).index)
    no_book_legend = ("- `no_own_venue_book`: the venue publishes no price book the collector captures (Cloudflare AI Gateway). Its bill is the "
                      "gateway log's estimate; the OpenRouter catalog appears only as a cross-venue reprice.\n"
                      if any(VENUES[r['venue']]['book'] is None for r in rows) else '')
    more_scope = (' This block also has one fresh first attempt per setting of ' + ', '.join(
        f"{v} (`{VENUES[v]['endpoint']}`" + (f", `{VENUES[v]['setting']}` only)" if VENUES[v]['setting'] else ', no setting)') for v in others)
        + '. Jev Router is the decision model behind Auto Code, so those two are not independent routers.') if others else ''
    detail = []
    for r in rows:
        settled = ('unknown: no receipt' if r['settled_usd'] is None else money(r['settled_usd'], 9)
                   + ('' if r['billed_before_promotion_usd'] in (None, r['settled_usd']) else f"<br>({money(r['billed_before_promotion_usd'], 9)} before promotion)"))
        evidence = ' · '.join(x for x in (link('receipt', r['receipt_url']), link('tests', r['test_log_url']),
                                          link('patch/review', r['review_url'])) if x) or '—'
        detail.append((f"{r['batch']}<br>{r['task']} · {r['difficulty']}", f"{short[r['venue']]} {r['policy']}<br>`{r['requested_policy']}`",
                       r['policy_confirmation'], f"{r['model'] or '—'}<br>{r['provider'] or '—'}",
                       '—' if r['input_tokens'] is None else f"{'unreported' if r['reasoning_tokens'] is None else format(r['reasoning_tokens'], ',')} / {r['cached_tokens'] or 0:,}",
                       '—' if r['input_tokens'] is None else f"{r['input_tokens']:,} / {r['output_tokens']:,}",
                       f"{r['latency_s']:.1f} s", settled, test_result(r), greptile(r), evidence, *quote_cells(r)))
    hypo = [(r['batch'].split('-')[0], short[r['venue']] + ' ' + r['policy'], r['model'], money(r['billed_before_promotion_usd']),
             'own venue' if r['venue'] == 'Architect' else '—' if r['hypothetical_reprice_architect_low_usd'] is None else money(r['hypothetical_reprice_architect_low_usd']) if r['hypothetical_reprice_architect_low_usd'] == r['hypothetical_reprice_architect_high_usd'] else f"{money(r['hypothetical_reprice_architect_low_usd'])} – {money(r['hypothetical_reprice_architect_high_usd'])}",
             money(r['hypothetical_reprice_openrouter_usd']) if VENUES[r['venue']]['book'] != 'openrouter' else 'own venue',
             money(r['hypothetical_reprice_vercel_usd'])) for r in rows if r['input_tokens'] is not None]
    coverage = {}
    for r in rows:
        k = (short[r['venue']], r['quote_context'], r['quote_coverage'] or 'none', r['quote_expiry_at_dispatch'] or '—')
        coverage[k] = coverage.get(k, 0) + 1
    contexts = {r['quote_context'] for r in rows}
    prospective = 'coordinated_capture' in contexts
    doc = f"""# Phase 2 native-routing first attempts: auditable table

Generated by `python3 scripts/quote_link.py join` from the attempt records in `results/phase2/*.json`, their receipts and the quote books. {len(rows)} first attempts, {sum(r['solved'] for r in rows)} test solves, {sum(r['reviewed_solve'] is True for r in rows)} reviewed solves (test solve plus Greptile 5/5){awaiting(rows)}. {'Some rows use a coordinated pre-dispatch capture; the rest say which source they use.' if prospective else 'No row is a prospective quote experiment: these blocks ran before coordinated cross-venue captures existed. Architect rows use the offer book the Architect runner saved just before sending; Auto Code rows use the scheduled 15-minute archive.'} Quotes are advertised list prices and expiring asks, not execution prices.

**In scope:** native Auto Code (cost_tier only) and native Architect Auto policies, one fresh first attempt per cell.{more_scope} **Out of scope:** the 77 archived December requests and the five historical Architect-balanced / OpenRouter general-Auto Kimi pairs, which used other protocols (output ceilings, price filters, general Auto). Repairs, retries, duplicates and calibrations are listed only in the spend ledger.

## How to read it

- **Requested vs confirmed.** The policy column shows what was sent. A tier is *confirmed* only when the response echoed it (Auto Code puts `auto-code-low`, `auto-code` or `auto-code-high` in the model field). Architect receipts echo the policy in `exchange.addressing.auto.policy` for auto-scored policies (economy, balanced, premium); cheapest is matched by the plain router and echoes none, so it stays *requested only*. The 14369-low body was overwritten before extraction: its tier, patch and tests are unconfirmed, but its charge is known from the generation record.
- **Solve** means the first submitted patch applied to the pinned base and every required test passed. Greptile is a separate opinion and is never 0 when missing.
- **Tokens** are reasoning / cached input, then input / output (output includes reasoning). Reported reasoning helps explain a bill. These runs cannot say whether extra reasoning, a different model, different hardware or anything else *caused* a cost or outcome.
- **Settled** is the cash charge; Architect promotions made some of them zero, so the pre-promotion bill (supplier plus exchange fee) is shown beside it. Unknown charges stay unknown.
- **Quote** is the newest book received before that attempt's dispatch. Architect dispatch times are the runner's request-file write immediately before sending, and its offer book is the one it saved about 25 s earlier ([Codex's reconciliation](../../reconciliation/architect-native-01/)). OpenRouter dispatch times are the client start, to the second, against the scheduled archive. Age is measured from book receipt. *Expiry* compares the matched Architect ask's `valid_until` with dispatch; OpenRouter catalog prices publish no expiry. An Architect ask *matches* when the bill's per-token input and output rates, net of the exchange fee, are within 0.5% of it. Public asks carry no supplier ID, so the supplier cannot be confirmed from quotes. OpenRouter provider prices need an endpoint panel, which these blocks did not have for the selected models.

## One row per first attempt

{table(['Block · task · difficulty', 'Arm · requested policy', 'Policy confirmation', 'Observed model / provider', 'Reasoning / cached', 'Input / output', 'Latency', 'Settled', 'Frozen tests', 'Greptile', 'Evidence', 'Quote source', 'Quote age at dispatch', 'Quote expiry at dispatch', 'Model / provider match'], detail)}

## Cost per solve, by arm

All attempts count toward spend, including failures. A ratio is *unresolved* when any charge in it is unknown and *undefined* with zero solves. {len({r['task'] for r in rows})} task{'s' if len({r['task'] for r in rows}) != 1 else ''} per arm: descriptive, not a ranking.

{table(['Venue', 'Arm', 'Attempts', 'Test solves', 'Reviewed solves', 'Settled spend', 'Settled per solve', 'Before promotion', 'Before promotion per solve', 'Reasoning tokens', 'Reasoning per solve'], summarise(rows, ('venue', 'policy')))}

## By block and venue

{table(['Block', 'Venue', 'Attempts', 'Test solves', 'Reviewed solves', 'Settled spend', 'Settled per solve', 'Before promotion', 'Before promotion per solve', 'Reasoning tokens', 'Reasoning per solve'], summarise(rows, ('batch', 'venue')))}

## Spend ledger

Every charge in these three blocks, with lines that are not first attempts kept apart.

{table(['Line', 'Requests', 'Settled', 'Before promotion', 'Treatment'], spend_ledger(rows))}

## Quote coverage

{table(['Venue', 'Quote context', 'Coverage', 'Expiry at dispatch', 'Attempts'], [(*k, v) for k, v in sorted(coverage.items())])}

- `offers`: the model had public asks in the newest Liquid book before dispatch; identity is by model name and billed rate only.
- `catalog_only`: OpenRouter's model-level catalog price. No endpoint panel covered the selected model, so the provider-level price is unobserved.
- `architect_runner_preflight`: the Liquid book the Architect runner saved before sending, hash-checked against the reconciliation CSV. It is not a coordinated cross-venue capture.
- `no_model_reported`: an HTTP error (524 timeout, 503 overloaded) with no receipt. A book preceded dispatch, but with no served model there is no applicable quote or charge.
{no_book_legend}
## Hypothetical repricing (not observed executions)

The same token counts valued at another venue's list price from the same book. Another venue could have chosen a different model, reasoned differently, cached differently or failed. Architect columns show the lowest and highest listed ask for that model name, excluding the exchange fee, whether or not the ask had expired. Revision, precision, region, service tier and latency terms are not matched.

{table(['Block', 'Arm', 'Selected model', 'Billed before promotion', 'Architect asks', 'OpenRouter catalog', 'Vercel catalog'], hypo)}
"""
    if tag:
        doc = doc.replace('# Phase 2 native-routing first attempts: auditable table', f'# Phase 2 block {args.batches}: auditable table', 1)
    (QUOTES / f'QUOTE-JOIN{tag}.md').write_text(doc)
    print(f'wrote quote-join{tag}.csv and QUOTE-JOIN{tag}.md ({len(rows)} attempts)')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('attach', help='record a capture-experiment result for a block')
    a.add_argument('--experiment-id', required=True)
    a.add_argument('--phase', choices=('pre', 'post'), default='pre')
    a.add_argument('--exit-code', type=int, required=True, help='exit code of capture-experiment (0, 3 or 75)')
    a.add_argument('--summary', help='the JSON line capture-experiment printed')
    a.add_argument('--manifest-copy', help='local copy of the manifest when the collector runs on another machine')
    a.set_defaults(run=attach)
    j = sub.add_parser('join', help='rebuild the joined table')
    j.add_argument('--scheduled', help='scheduled archive root (the folder holding YYYY-MM-DD folders)')
    j.add_argument('--collector-data', default=str(QUOTES / 'captures'),
                   help='collector data directory holding experiments/<id>/<run>/manifest.json (default: the mirrored captures)')
    j.add_argument('--batches', default='-native-01', help='include records whose batch contains this text (default: the three replicate-1 blocks)')
    j.set_defaults(run=join)
    args = p.parse_args(argv)
    args.run(args)


if __name__ == '__main__':
    sys.exit(main())
