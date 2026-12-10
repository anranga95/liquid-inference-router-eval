"""Offline tests for the block runner's arm definitions. Nothing here sends a request."""
import contextlib
import io
import json
import random
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cf_gateway_client as cf  # noqa: E402
import openrouter_block as ob  # noqa: E402


class ArmDefinitions(unittest.TestCase):
    def test_auto_code_body_is_what_earlier_blocks_sent(self):
        body = ob.request_body('auto-code', 'low', 'PROMPT', 'sid')
        self.assertEqual(body, {'model': 'openrouter/auto-code', 'messages': [{'role': 'user', 'content': 'PROMPT'}],
                                'session_id': 'sid', 'plugins': [{'id': 'auto-router', 'cost_tier': 'low'}]})
        self.assertEqual(ob.request_headers('auto-code'), {'X-OpenRouter-Metadata': 'enabled'})

    def test_auto_code_order_and_folder_are_unchanged(self):
        expected = ['low', 'medium', 'high']
        random.Random(1234).shuffle(expected)
        self.assertEqual(ob.arm_order('auto-code', 1234), expected)
        self.assertEqual(ob.out_dir('/x', 'block-01', 'auto-code'), Path('/x/block-01'))
        self.assertTrue(ob.new_session_id('block-01', 'auto-code', 'low').startswith('orp2-block-01-low-'))

    def test_jev_router_sends_its_own_slug_and_plugin(self):
        body = ob.request_body('jev-router', 'high', 'P', 'sid')
        self.assertEqual((body['model'], body['plugins']), ('typesafe/jev-router', [{'id': 'jev-router', 'cost_tier': 'high'}]))
        self.assertEqual(sorted(ob.ROUTERS['jev-router']['arms']), ['high', 'low', 'medium'])
        self.assertEqual(ob.out_dir('/x', 'block-01', 'jev-router'), Path('/x/block-01/jev-router'))

    def test_pareto_scores_fall_in_the_documented_tiers_and_run_upward(self):
        arms = ob.ROUTERS['pareto-code']['arms']
        self.assertLess(arms['low'], 0.33)
        self.assertTrue(0.33 <= arms['medium'] < 0.66)
        self.assertGreaterEqual(arms['high'], 0.66)
        for seed in range(5):  # nested tiers: the order is fixed, whatever the seed
            self.assertEqual(ob.arm_order('pareto-code', seed), ['low', 'medium', 'high'])
        body = ob.request_body('pareto-code', 'medium', 'P', 'sid')
        self.assertEqual((body['model'], body['plugins']), ('openrouter/pareto-code', [{'id': 'pareto-router', 'min_coding_score': 0.5}]))

    def test_cloudflare_auto_has_one_arm_no_plugin_and_skips_the_cache(self):
        self.assertEqual(ob.arm_order('cloudflare-auto', 7), ['default'])
        body = ob.request_body('cloudflare-auto', 'default', 'P', 'sid')
        self.assertEqual(body, {'model': 'cloudflare/auto', 'messages': [{'role': 'user', 'content': 'P'}]})
        self.assertEqual(ob.request_headers('cloudflare-auto'), {'cf-aig-skip-cache': 'true'})

    def test_no_arm_sends_a_limit_a_reasoning_hint_or_a_filter(self):
        allowed = {'model', 'messages', 'session_id', 'plugins'}
        for router, spec in ob.ROUTERS.items():
            for label in spec['arms']:
                body = ob.request_body(router, label, 'P', 'sid', 0.42 if router == 'architect' else None)
                if router == 'architect':
                    self.assertEqual((set(body), body['exchange']), ({'model', 'messages', 'exchange'}, {'cap_usd': 0.42, 'response_cache': False}))
                    continue
                self.assertLessEqual(set(body), allowed, router)
                for plugin in body.get('plugins', []):
                    self.assertEqual(set(plugin), {'id', spec['setting']}, router)

    def test_every_arm_gets_its_own_session(self):
        ids = {ob.new_session_id('block-01', r, l) for r, spec in ob.ROUTERS.items() for l in spec['arms'] for _ in range(3)}
        self.assertEqual(len(ids), 3 * sum(len(spec['arms']) for spec in ob.ROUTERS.values()))

    def test_venue_names_are_distinct_and_recorded(self):
        venues = [spec['venue'] for spec in ob.ROUTERS.values()]
        self.assertEqual(len(set(venues)), len(venues))
        self.assertIn('plugins[pareto-router].min_coding_score only', ob.controls('pareto-code'))
        self.assertIn('no setting', ob.controls('cloudflare-auto'))


class Architect(unittest.TestCase):
    CAPS = {'premium': 2.24, 'cheapest': 0.42, 'balanced': 0.42, 'economy': 0.42}

    def test_body_is_the_one_the_earlier_sender_staged(self):
        body = ob.request_body('architect', 'premium', 'P', 'sid', 2.24)
        self.assertEqual(json.dumps(body), '{"model": "architect.auto:premium", "messages": [{"role": "user", "content": "P"}], '
                                           '"exchange": {"cap_usd": 2.24, "response_cache": false}}')
        with self.assertRaises(ValueError):
            ob.request_body('architect', 'premium', 'P', 'sid')

    def test_staged_pytest_bodies_are_reproduced_byte_for_byte(self):
        import hashlib
        repo = Path(__file__).resolve().parents[1]
        prompt = (repo / 'manifests/pytest/15439/prompt.txt').read_bytes().decode('utf-8')
        staged = json.loads((repo / 'manifests/blocks/pytest15439-quote-01/architect-runner/staged-bodies.sha256.json').read_text())
        for arm, cap in self.CAPS.items():
            sent = json.dumps(ob.request_body('architect', arm, prompt, 'sid', cap)).encode()
            self.assertEqual(hashlib.sha256(sent).hexdigest(), staged[arm], arm)

    def test_session_id_is_a_header_and_looks_like_the_old_client_id(self):
        import architect_client as ac
        sid = ob.new_session_id('block-01', 'architect', 'premium')
        self.assertRegex(sid, r'^[0-9a-f]{32}$')
        self.assertEqual(ac.headers(sid), {'x-architect-explain': 'true', 'x-session-id': sid})
        self.assertNotIn('session_id', ob.request_body('architect', 'premium', 'P', sid, 2.24))

    def test_published_receipts_give_the_settled_charge_and_a_timeout_gives_none(self):
        import architect_client as ac
        ev = Path(__file__).resolve().parents[1] / 'results/phase2/evidence'
        settled = {'premium': 0.805031241, 'balanced': 0.041028698, 'cheapest': 0.0}
        for arm, usd in settled.items():
            receipt = json.loads((ev / f'pytest15439-quote-01-architect-{arm}/receipt.json').read_text())
            rcpt = receipt.get('exchange') or receipt
            self.assertEqual(ac.charge({'job_id': rcpt.get('job_id'), 'charge': rcpt.get('charge')}), usd, arm)
        self.assertIsNone(ac.charge(ac.receipt(b'{}')))
        self.assertIsNone(ac.charge(ac.receipt(b"TimeoutError('timed out')")))
        self.assertIsNone(ac.charge({'charge': {'total_usd': 0.0}}))  # no job ID: not a settlement

    def test_an_unbilled_arm_is_held_at_its_full_buyer_cap(self):
        arms = [{'exchange_charge_usd': 0.8, 'buyer_cap_usd': 2.24}, {'exchange_charge_usd': None, 'buyer_cap_usd': 0.42}]
        spent = ob.exposure(arms)
        self.assertEqual((round(spent['usd'], 2), spent['unknown_bills']), (1.22, 1))
        self.assertEqual(ob.arm_bill(arms[0]), (0.8, 'architect_exchange_receipt'))

    def test_missing_key_is_reported_by_name_only(self):
        import architect_client as ac
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(ac.describe(environ={}, env_file=Path(tmp) / 'none.env')['configured'])
            env = Path(tmp) / '.env'
            env.write_text('LIQUID_INFERENCE_API_KEY=s3cr3t-value\n')
            self.assertEqual(ac.describe(environ={}, env_file=env), {'configured': True})


class Bills(unittest.TestCase):
    GEN = {'generation_record': {'data': {'total_cost': 0.25}}}

    def test_bill_sources_in_order_of_authority(self):
        self.assertEqual(ob.arm_bill(self.GEN), (0.25, 'openrouter_generation_record'))
        self.assertEqual(ob.arm_bill({'gateway_log': {'cost': 0.1}}), (0.1, 'cloudflare_gateway_log_estimate'))
        self.assertEqual(ob.arm_bill({'generation_record': None, 'response_usage_cost_usd': 0.3}), (0.3, 'response_usage_cost'))
        self.assertEqual(ob.arm_bill({'generation_record': {'data': {}}, 'gateway_log': None}), (None, None))

    def test_a_zero_bill_is_a_bill_but_an_unknown_one_is_not_zero(self):
        self.assertEqual(ob.arm_bill({'generation_record': {'data': {'total_cost': 0}}})[0], 0.0)
        lost = {'generation_record': None}
        self.assertEqual(ob.exposure([self.GEN, lost], key_usage_delta=1.5)['usd'], 1.5)
        self.assertEqual(ob.exposure([self.GEN, lost], key_usage_delta=0.1)['usd'], 0.25)
        self.assertIsNone(ob.exposure([lost], key_usage_delta=None)['usd'])

    def test_known_bills_ignore_other_traffic_on_a_shared_key(self):
        spent = ob.exposure([self.GEN, self.GEN], key_usage_delta=9.0)
        self.assertEqual((spent['usd'], spent['unknown_bills']), (0.5, 0))


class Cloudflare(unittest.TestCase):
    def test_routing_headers_are_read_whatever_their_case(self):
        route = cf.routing({'Cf-Aig-Routed-Model': 'openai/gpt-6-luna', 'cf-aig-routing-reason': 'cost_optimal_within_pool',
                            'CF-AIG-LOG-ID': 'log-1', 'content-type': 'application/json'})
        self.assertEqual((route['routed_model'], route['routing_reason'], route['log_id']),
                         ('openai/gpt-6-luna', 'cost_optimal_within_pool', 'log-1'))
        self.assertIsNone(route['routing_decision_id'])

    def test_missing_settings_name_the_variables_and_no_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(cf.NotConfigured) as e:
                cf.settings(environ={'CLOUDFLARE_ACCOUNT_ID': 'acct-secret'}, config=Path(tmp) / 'none.env')
            self.assertIn('CLOUDFLARE_GATEWAY_ID, CLOUDFLARE_API_TOKEN', str(e.exception))
            self.assertNotIn('acct-secret', str(e.exception))
            self.assertFalse(cf.describe(environ={}, config=Path(tmp) / 'none.env')['configured'])

    def test_settings_come_from_the_file_and_describe_hides_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'aig.env'
            config.write_text('# comment\nCLOUDFLARE_ACCOUNT_ID=acct9f3\nCLOUDFLARE_GATEWAY_ID=study\nCLOUDFLARE_API_TOKEN="s3cr3t-value"\n')
            s = cf.settings(environ={}, config=config)
            self.assertEqual(cf.chat_url(s), 'https://gateway.ai.cloudflare.com/v1/acct9f3/study/compat/chat/completions')
            self.assertEqual(cf.log_url(s, 'log-1'), 'https://api.cloudflare.com/client/v4/accounts/acct9f3/ai-gateway/gateways/study/logs/log-1')
            shown = json.dumps(cf.describe(environ={}, config=config))
            self.assertNotIn('s3cr3t-value', shown)
            self.assertNotIn('acct9f3', shown)

    def test_log_summary_keeps_cost_and_tokens_and_drops_bodies(self):
        doc = {'success': True, 'result': {'id': 'log-1', 'model': 'openai/gpt-6-luna', 'tokens_in': 10, 'tokens_out': 5,
                                           'cost': 0.0001, 'request': {'messages': ['x']}, 'response': {'choices': []}}}
        self.assertEqual(cf.summarise_log(doc), {'id': 'log-1', 'model': 'openai/gpt-6-luna', 'tokens_in': 10, 'tokens_out': 5, 'cost': 0.0001})


class DryRun(unittest.TestCase):
    """The dry run plans, reads the balance and stops. A POST here is a test failure."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.prompt = self.root / 'prompt.txt'
        self.prompt.write_text('PROMPT')
        self.saved = (ob.QUOTES, sys.modules.get('or_client'))
        ob.QUOTES = self.root / 'quotes'
        ob.QUOTES.mkdir()
        self.posts = []
        fake = types.ModuleType('or_client')
        fake.post = lambda *a, **k: self.posts.append(a) or self.fail('dry run sent a request')
        fake.get = lambda path, timeout=60: (200, json.dumps({'data': {'total_credits': 30, 'total_usage': 8, 'usage': 8}}).encode())
        sys.modules['or_client'] = fake

    def tearDown(self):
        ob.QUOTES = self.saved[0]
        if self.saved[1] is None:
            sys.modules.pop('or_client', None)
        else:
            sys.modules['or_client'] = self.saved[1]
        self.tmp.cleanup()

    def run_dry(self, router, command=ob.dispatch):
        import hashlib
        a = types.SimpleNamespace(router=router, experiment_id='block-01', replicate=1, task='t', prompt=str(self.prompt),
                                  prompt_sha256=hashlib.sha256(b'PROMPT').hexdigest(), approved_usd=1.0, out=str(self.root / 'out'),
                                  seed=3, dry_run=True, quotes_dir=None)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            command(a)
        return text.getvalue()

    def test_dry_run_sends_nothing_and_writes_nothing_for_each_openrouter_router(self):
        for router in ('auto-code', 'jev-router', 'pareto-code'):
            out = self.run_dry(router)
            self.assertIn('dry run: no request sent', out)
            self.assertIn(ob.ROUTERS[router]['model'], out)
        self.assertEqual(self.posts, [])
        self.assertFalse((self.root / 'out').exists())

    def test_probe_dry_run_prints_the_tiny_request_only(self):
        out = self.run_dry('pareto-code', ob.probe)
        self.assertIn('"max_tokens": 64', out)
        self.assertIn('"min_coding_score": 0.2', out)
        self.assertEqual(self.posts, [])
        self.assertFalse((self.root / 'out').exists())

    def test_wrong_prompt_hash_stops_before_anything(self):
        a = types.SimpleNamespace(router='jev-router', experiment_id='block-01', replicate=1, task='t', prompt=str(self.prompt),
                                  prompt_sha256='0' * 64, approved_usd=1.0, out=str(self.root / 'out'), seed=3, dry_run=False, quotes_dir=None)
        with self.assertRaises(SystemExit):
            ob.dispatch(a)
        self.assertEqual(self.posts, [])

    def test_quote_age_names_the_block_capture_and_lists_the_earlier_one(self):
        t = datetime.now(timezone.utc)

        def cap(run, role, ago):
            done = (t - timedelta(seconds=ago)).isoformat()
            return {'phase': 'pre', 'role': role, 'run_id': run, 'manifest': f'/m/{run}.json', 'manifest_sha256': run * 2,
                    'capture_complete': True, 'completed_utc': done, 'models': []}
        (ob.QUOTES / 'block-01.json').write_text(json.dumps({'max_quote_age_s': 300, 'clock_offset': {'offset_s': 0.0}, 'captures': [
            cap('early', 'router_candidates', 370), cap('main', 'block_dispatch', 60)]}))
        q = ob.freshness('block-01', t)
        self.assertEqual((q['quote_capture_run_id'], q['quote_evidence_at_dispatch']), ('main', 'fresh'))
        self.assertEqual([(o['run_id'], o['role'], round(o['age_at_dispatch_s'])) for o in q['other_pre_captures']],
                         [('early', 'router_candidates', 370)])


if __name__ == '__main__':
    unittest.main()
