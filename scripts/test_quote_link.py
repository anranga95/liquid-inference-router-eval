"""Offline tests for quote_link.py. Fixtures are synthetic; nothing here is evidence."""
import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import quote_link  # noqa: E402

T0 = datetime(2026, 12, 10, 3, 0, 0, tzinfo=timezone.utc)
ALIASES = [{'key': 'm', 'liquid': 'model-a', 'openrouter': 'pub/model-a', 'vercel': 'pub/model-a',
            'served_ids': ['model-a', 'pub/model-a-20260101']}]


def book(folder, feed, received, response):
    path = folder / received.strftime('%Y-%m-%d') / (received.strftime('%H%M%S%f') + '-' + feed + '.json.gz')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps({'received_utc': received.isoformat(), 'response': response}).encode()))
    return path


def offer(valid_until, rate_in='1.0', rate_out='2.0'):
    return {'model': 'model-a', 'region': 'us', 'precision': 'fp8', 'valid_until': valid_until.isoformat(),
            'pricing': [{'billable': 'input.text', 'unit': 'mtok', 'usd': float(rate_in)},
                        {'billable': 'output.text', 'unit': 'mtok', 'usd': float(rate_out)}]}


CATALOG = {'data': [{'id': 'pub/model-a', 'canonical_slug': 'pub/model-a-20260101',
                     'pricing': {'prompt': '0.000003', 'completion': '0.000015', 'input_cache_read': '0.0000003'}},
                    {'id': 'pub/model-a:batch', 'canonical_slug': 'pub/model-a-20260101',
                     'pricing': {'prompt': '0.0000015', 'completion': '0.0000075'}}]}
PANEL = {'data': {'endpoints': [{'provider_name': 'Alpha', 'quantization': 'fp8', 'pricing': {'prompt': '0.000002', 'completion': '0.00001'}},
                                {'provider_name': 'Beta', 'quantization': 'fp8', 'pricing': {'prompt': '0.000003', 'completion': '0.000015'}}]}}
VERCEL = {'data': [{'id': 'pub/model-a', 'pricing': {'input': '0.000003', 'output': '0.000015'}}]}


def record(venue, **extra):
    base = {'batch': 'block-01', 'task': 't', 'difficulty': 'easy', 'replicate': 1, 'venue': venue,
            'policy': 'balanced' if venue == 'Architect' else 'low', 'request_id': 'r1',
            'model': 'model-a' if venue == 'Architect' else 'pub/model-a-20260101', 'provider': 'Alpha',
            'input_tokens': 1000, 'cached_tokens': 0, 'output_tokens': 100, 'reasoning_tokens': 60,
            'settled_usd': 0.0035, 'latency_s': 5.0, 'status': 'Applied', 'tests_passed': 3, 'tests_required': 3,
            'test_exit': 0, 'greptile_score': None, 'receipt_url': None}
    base.update(extra)
    return base


class Join(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        quote_link.ROOT = self.root / 'phase2'
        quote_link.QUOTES = quote_link.ROOT / 'quotes'
        quote_link.QUOTES.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def scheduled(self):
        history = self.root / 'history'
        book(history, 'liquid', T0, [offer(T0 + timedelta(minutes=2)), offer(T0 + timedelta(minutes=20), '1.5', '3.0')])
        book(history, 'openrouter', T0, CATALOG)
        book(history, 'openrouter-pub_model-a', T0, PANEL)
        book(history, 'vercel', T0, VERCEL)
        book(history, 'openrouter', T0 + timedelta(minutes=30), {'data': []})  # later book must never be used
        return quote_link.Books(scheduled=history)

    def test_a_test_solve_without_a_greptile_score_is_pending_not_unreviewed(self):
        base = {'status': 'Applied', 'tests_passed': 3, 'tests_required': 3, 'test_exit': 0}
        self.assertIsNone(quote_link.reviewed_solve({**base, 'greptile_score': None}))
        self.assertTrue(quote_link.reviewed_solve({**base, 'greptile_score': 5}))
        self.assertFalse(quote_link.reviewed_solve({**base, 'greptile_score': 4}))
        self.assertFalse(quote_link.reviewed_solve({**base, 'greptile_score': None, 'greptile_status': 'not reviewed'}))
        self.assertEqual(quote_link.greptile({**base, 'greptile_score': None, 'greptile_status': 'not reviewed', 'reviewed_solve': False}), 'not reviewed (tests-only block)')
        self.assertFalse(quote_link.reviewed_solve({'status': 'No applicable diff', 'tests_passed': None, 'tests_required': 3, 'test_exit': None}))

    def test_scheduled_context_uses_newest_book_before_dispatch_and_endpoint_price(self):
        row = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=(T0 + timedelta(minutes=10)).isoformat()),
                                  self.scheduled(), ALIASES)
        self.assertEqual((row['quote_context'], row['quote_coverage'], row['quote_age_s']), ('scheduled_archive', 'endpoint_panel', 600.0))
        self.assertEqual(row['quote_identity'], 'catalog_revision_equals_served')
        self.assertEqual(row['quote_implied_usd'], Decimal('0.003'))
        self.assertEqual(row['bill_minus_quote_usd'], Decimal('0.0005'))
        self.assertEqual(row['hypothetical_reprice_vercel_usd'], Decimal('0.0045'))

    def test_catalog_only_when_no_panel_and_batch_variant_is_not_matched(self):
        books = self.scheduled()
        next((self.root / 'history').glob('*/*-openrouter-pub_model-a.json.gz')).unlink()
        row = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=(T0 + timedelta(minutes=1)).isoformat()), books, ALIASES)
        self.assertEqual((row['quote_coverage'], row['quote_in_per_m']), ('catalog_only', Decimal('3.000000')))

    def test_offer_expiry_is_checked_against_each_arms_dispatch(self):
        books = self.scheduled()
        early = quote_link.join_one(record('Architect', dispatch_utc=(T0 + timedelta(minutes=1)).isoformat()), books, ALIASES)
        late = quote_link.join_one(record('Architect', dispatch_utc=(T0 + timedelta(minutes=10)).isoformat()), books, ALIASES)
        self.assertEqual((early['offers_listed'], early['offers_unexpired_at_dispatch']), (2, 2))
        self.assertEqual((late['offers_listed'], late['offers_unexpired_at_dispatch']), (2, 1))

    def test_same_provider_service_tiers_are_told_apart_by_the_bill(self):
        tiers = {'data': {'endpoints': [
            {'provider_name': 'Alpha', 'service_tier': 'flex', 'tag': 'alpha/flex', 'pricing': {'prompt': '0.0000015', 'completion': '0.0000075'}},
            {'provider_name': 'Alpha', 'service_tier': None, 'tag': 'alpha', 'pricing': {'prompt': '0.000003', 'completion': '0.000015'}},
            {'provider_name': 'Alpha', 'service_tier': 'priority', 'tag': 'alpha/priority', 'pricing': {'prompt': '0.0000054', 'completion': '0.000027'}}]}}
        history = self.root / 'history'
        book(history, 'openrouter', T0, CATALOG)
        book(history, 'openrouter-pub_model-a', T0, tiers)
        books = quote_link.Books(scheduled=history)
        when = (T0 + timedelta(minutes=1)).isoformat()
        standard = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=when, settled_usd=0.0045), books, ALIASES)
        self.assertEqual(standard['quote_coverage'], 'endpoint_panel')
        self.assertIn('standard tier (alpha)', standard['provider_match'])
        unmatched = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=when, settled_usd=0.01), books, ALIASES)
        self.assertEqual(unmatched['quote_coverage'], 'catalog_only')
        self.assertIn('ambiguous: 3 endpoints', unmatched['provider_match'])

    def test_requested_tier_is_confirmed_only_by_an_echo(self):
        when = (T0 + timedelta(minutes=1)).isoformat()
        books = self.scheduled()
        echoed = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=when, echoed_tier='auto-code-low'), books, ALIASES)
        lost = quote_link.join_one(record('OpenRouter Auto Code', dispatch_utc=when, echoed_tier=None, status='Response lost; not graded',
                                          tests_passed=None, test_exit=None), books, ALIASES)
        self.assertTrue(echoed['policy_confirmation'].startswith('confirmed'))
        self.assertEqual(lost['policy_confirmation'], 'requested only: response body lost')
        self.assertFalse(lost['solved'])

    def test_architect_policy_is_confirmed_only_by_the_receipts_auto_block(self):
        def label(policy, addressing):
            return quote_link.policy_confirmation({'venue': 'Architect', 'policy': policy},
                                                  {'request_id': 'j', 'http_status': 200, 'exchange': {'addressing': addressing}})
        self.assertEqual(label('premium', {'auto': {'policy': 'premium'}}), 'confirmed: receipt echoed premium')
        self.assertEqual(label('balanced', {'auto': {'policy': 'economy'}}), 'mismatch: receipt echoed economy')
        self.assertEqual(label('cheapest', {'match_type': 'router'}), 'requested only: receipt does not echo the policy')
        self.assertEqual(quote_link.policy_confirmation({'venue': 'Architect', 'policy': 'economy'}, {'http_status': 524}),
                         'requested only: no response')

    def test_other_routers_state_their_own_endpoint_and_setting(self):
        when = (T0 + timedelta(minutes=1)).isoformat()
        books = self.scheduled()
        jev = quote_link.join_one(record('TypeSafe Jev Router', dispatch_utc=when, policy='high', echoed_tier='high'), books, ALIASES)
        odd = quote_link.join_one(record('TypeSafe Jev Router', dispatch_utc=when, policy='high', echoed_tier='jev-high'), books, ALIASES)
        pareto = quote_link.join_one(record('OpenRouter Pareto Code', dispatch_utc=when, policy='medium', router_setting_value=0.5,
                                            echoed_tier='medium'), books, ALIASES)
        moved = quote_link.join_one(record('OpenRouter Pareto Code', dispatch_utc=when, policy='medium', router_setting_value=0.5,
                                           echoed_tier='high'), books, ALIASES)
        silent = quote_link.join_one(record('OpenRouter Pareto Code', dispatch_utc=when, policy='medium', router_setting_value=0.5), books, ALIASES)
        self.assertEqual(jev['requested_policy'], 'typesafe/jev-router cost_tier=high')
        self.assertTrue(jev['policy_confirmation'].startswith('confirmed'))
        self.assertTrue(odd['policy_confirmation'].startswith('unverified'))
        self.assertEqual(pareto['requested_policy'], 'openrouter/pareto-code min_coding_score=0.5')
        self.assertEqual(pareto['policy_confirmation'], 'confirmed: router served tier medium')
        self.assertTrue(moved['policy_confirmation'].startswith('mismatch'))
        self.assertTrue(silent['policy_confirmation'].startswith('requested only'))
        self.assertEqual(pareto['quote_coverage'], 'endpoint_panel')  # an OpenRouter-hosted router is priced from OpenRouter's books

    def test_cloudflare_has_no_own_book_and_openrouter_is_only_a_reprice(self):
        aliases = [dict(ALIASES[0], served_ids=ALIASES[0]['served_ids'] + ['pub/model-a'])]
        row = quote_link.join_one(record('Cloudflare AI Gateway Auto', dispatch_utc=(T0 + timedelta(minutes=1)).isoformat(), policy='default',
                                         model='pub/model-a', provider='pub', bill_basis='gateway log estimate'), self.scheduled(), aliases)
        self.assertEqual((row['requested_policy'], row['policy_confirmation']),
                         ('cloudflare/auto (no setting)', 'no setting to confirm: the router takes none'))
        self.assertEqual((row['quote_coverage'], row['quote_implied_usd'], row['bill_minus_quote_usd']), ('no_own_venue_book', None, None))
        self.assertEqual(row['hypothetical_reprice_openrouter_usd'], Decimal('0.0045'))
        self.assertIn('Bill basis: gateway log estimate.', row['notes'])

    def test_unknown_bill_stays_unknown_in_the_ratios(self):
        when = (T0 + timedelta(minutes=1)).isoformat()
        rows = [quote_link.join_one(record('OpenRouter Pareto Code', dispatch_utc=when, settled_usd=s), self.scheduled(), ALIASES)
                for s in (0.0035, None)]
        line = quote_link.summarise(rows, ('venue', 'policy'))[0]
        self.assertIn('1 unknown', line[5])
        self.assertEqual(line[6], 'unresolved: unknown charge')

    def test_no_dispatch_time_means_no_quote_join(self):
        row = quote_link.join_one(record('Architect', model=None, input_tokens=None, output_tokens=None, settled_usd=None),
                                  self.scheduled(), ALIASES)
        self.assertEqual((row['quote_context'], row['quote_received_utc']), ('none', None))

    def coordinated(self, received):
        data = self.root / 'data'
        folder = data / 'experiments' / 'block-01' / 'run-1'
        feeds = []
        for feed, response in (('liquid', [offer(received + timedelta(minutes=3))]), ('openrouter', CATALOG), ('vercel', VERCEL)):
            path = book(folder / 'books', feed, received, response)
            feeds.append({'feed': feed, 'outcome': 'saved', 'file': str(path.relative_to(data)), 'received_utc': received.isoformat(),
                          'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'rows': 1})
        manifest = {'experiment_id': 'block-01', 'run_id': 'run-1', 'phase': 'pre', 'capture_complete': True, 'models': [],
                    'requested_utc': received.isoformat(), 'completed_utc': received.isoformat(), 'feeds': feeds}
        (folder / 'manifest.json').write_text(json.dumps(manifest))
        return quote_link.Books(collector_data=data), folder / 'manifest.json'

    def test_coordinated_capture_is_used_and_its_books_are_hash_checked(self):
        books, manifest = self.coordinated(T0)
        linked = record('Architect', experiment_id='block-01', quote_capture_run_id='run-1',
                        dispatch_utc=(T0 + timedelta(minutes=5)).isoformat())
        row = quote_link.join_one(linked, books, ALIASES)
        self.assertEqual((row['quote_context'], row['quote_age_s'], row['offers_unexpired_at_dispatch']), ('coordinated_capture', 300.0, 0))
        self.assertEqual(row['quote_manifest_sha256'], hashlib.sha256(manifest.read_bytes()).hexdigest())
        tampered = next((manifest.parent / 'books').glob('*/*-liquid.json.gz'))
        tampered.write_bytes(tampered.read_bytes() + b'x')
        with self.assertRaises(SystemExit):
            quote_link.join_one(linked, quote_link.Books(collector_data=self.root / 'data'), ALIASES)

    def test_endpoint_panel_from_an_earlier_supplementary_capture_is_used_and_aged(self):
        books, _ = self.coordinated(T0)
        data = self.root / 'data'
        early = T0 - timedelta(seconds=310)
        folder = data / 'experiments' / 'block-01' / 'run-0'
        path = book(folder / 'books', 'openrouter-pub_model-a', early, PANEL)
        (folder / 'manifest.json').write_text(json.dumps({'experiment_id': 'block-01', 'run_id': 'run-0', 'phase': 'pre', 'feeds': [
            {'feed': 'openrouter-pub_model-a', 'outcome': 'saved', 'file': str(path.relative_to(data)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}]}))
        (quote_link.QUOTES / 'block-01.json').write_text(json.dumps({'max_quote_age_s': 300, 'captures': []}))
        linked = record('TypeSafe Jev Router', experiment_id='block-01', quote_capture_run_id='run-1',
                        dispatch_utc=(T0 + timedelta(seconds=60)).isoformat())
        without = quote_link.join_one(linked, books, ALIASES)
        with_panel = quote_link.join_one(dict(linked, quote_panel_capture_run_id='run-0'), books, ALIASES)
        self.assertEqual((without['quote_coverage'], with_panel['quote_coverage']), ('catalog_only', 'endpoint_panel'))
        self.assertEqual((with_panel['quote_age_s'], with_panel['quote_freshness']), (60.0, 'fresh'))  # the catalog book is the block capture's
        self.assertIn('supplementary capture run-0, received 370 s before dispatch, over the 300 s limit: stale.', with_panel['notes'])

    def test_capture_received_after_dispatch_is_not_a_pre_request_quote(self):
        books, _ = self.coordinated(T0)
        row = quote_link.join_one(record('Architect', experiment_id='block-01', quote_capture_run_id='run-1',
                                         dispatch_utc=(T0 - timedelta(minutes=1)).isoformat()), books, ALIASES)
        self.assertIsNone(row['quote_received_utc'])
        self.assertIn('executable quote evidence missing', row['notes'])

    def test_attach_records_busy_capture_without_a_manifest(self):
        args = type('A', (), {'experiment_id': 'block-01', 'phase': 'pre', 'exit_code': 75, 'manifest_copy': None,
                              'summary': json.dumps({'outcome': 'collector_busy', 'run_id': 'run-9', 'manifest': None})})
        quote_link.attach(args)
        ledger = json.loads((quote_link.QUOTES / 'block-01.json').read_text())
        self.assertEqual((ledger['captures'][0]['outcome'], ledger['captures'][0]['manifest']), ('collector_busy', None))

    def test_attach_records_manifest_hash_and_refuses_a_second_copy(self):
        _, manifest = self.coordinated(T0)
        args = type('A', (), {'experiment_id': 'block-01', 'phase': 'pre', 'exit_code': 0, 'manifest_copy': None,
                              'summary': json.dumps({'outcome': 'complete', 'run_id': 'run-1', 'manifest': str(manifest)})})
        quote_link.attach(args)
        entry = json.loads((quote_link.QUOTES / 'block-01.json').read_text())['captures'][0]
        self.assertEqual(entry['manifest_sha256'], hashlib.sha256(manifest.read_bytes()).hexdigest())
        with self.assertRaises(SystemExit):
            quote_link.attach(args)


if __name__ == '__main__':
    unittest.main()
