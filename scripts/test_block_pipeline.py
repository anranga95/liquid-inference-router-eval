"""Offline tests for the block manifest checks and the post-dispatch pipeline. Nothing here sends a request."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import block_pipeline as bp  # noqa: E402
import start_block  # noqa: E402

DIFF = 'diff --git a/src/pkg/mod.py b/src/pkg/mod.py\n--- a/src/pkg/mod.py\n+++ b/src/pkg/mod.py\n@@ -1 +1 @@\n-old\n+new\n'


def manifest(**over):
    m = {'approval': {'total_usd': 7.0, 'source': 'user, 2026-12-11'}, 'captures': {'block_dispatch': ['a/b']},
         'routers': {'auto-code': {'approved_usd': 3.5},
                     'architect': {'approved_usd': 3.5, 'arm_caps': {'premium': 2.24, 'cheapest': 0.42, 'balanced': 0.42, 'economy': 0.42}}}}
    m.update(over)
    return m


class Extraction(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'base/src/pkg').mkdir(parents=True)
        (self.root / 'base/src/pkg/mod.py').write_text('old\n')

    def tearDown(self):
        self.tmp.cleanup()

    def run_case(self, content):
        raw = self.root / 'r.raw'
        raw.write_text(content if content.startswith('Timeout') else json.dumps({'choices': [{'message': {'content': content}}]}))
        return bp.extract_one('x', raw, self.root / 'patches', 'src/', self.root / 'base')

    def test_first_fenced_diff_on_production_paths_that_applies(self):
        r = self.run_case('Here.\n```diff\n' + DIFF + '```\n```diff\nignored second block\n```')
        self.assertEqual((r['status'], r['paths']), ('applicable', ['src/pkg/mod.py']))
        self.assertEqual((self.root / 'patches/x.diff').read_text(), DIFF)

    def test_each_failure_has_its_own_status(self):
        self.assertEqual(self.run_case('')['status'], 'empty_response')
        self.assertEqual(self.run_case('no patch')['status'], 'no_diff_block')
        self.assertEqual(self.run_case("TimeoutError('timed out')")['status'], 'unreadable_response')
        self.assertEqual(self.run_case('```diff\n' + DIFF.replace('-old', '-missing') + '```')['status'], 'apply_failed')

    def test_a_patch_touching_tests_or_other_trees_is_rejected_whole(self):
        for path in ('src/pkg/test_mod.py', 'testing/test_x.py', 'docs/x.rst'):
            r = self.run_case('```diff\n' + DIFF + DIFF.replace('src/pkg/mod.py', path) + '```')
            self.assertEqual((r['status'], r['bad']), ('non_production_paths', [path]))


class ManifestChecks(unittest.TestCase):
    def test_a_complete_manifest_passes(self):
        self.assertEqual(start_block.check(manifest()), [])

    def test_nothing_starts_without_a_recorded_approval(self):
        self.assertTrue(any('approval.source' in p for p in start_block.check(manifest(approval={'total_usd': 7.0}))))
        self.assertTrue(any('no approved_usd' in p for p in start_block.check(manifest(routers={'jev-router': {}}))))

    def test_router_figures_cannot_exceed_the_approved_total(self):
        self.assertTrue(any('over approval.total_usd' in p for p in start_block.check(manifest(approval={'total_usd': 5.0, 'source': 'user'}))))

    def test_architect_needs_four_caps_within_its_figure(self):
        over = manifest(routers={'architect': {'approved_usd': 3.0, 'arm_caps': {'premium': 2.24, 'cheapest': 0.42, 'balanced': 0.42, 'economy': 0.42}}})
        three = manifest(routers={'architect': {'approved_usd': 3.5, 'arm_caps': {'premium': 2.24, 'cheapest': 0.42, 'balanced': 0.42}}})
        self.assertTrue(any('arm_caps' in p for p in start_block.check(over)))
        self.assertTrue(any('arm_caps' in p for p in start_block.check(three)))

    def test_a_dry_run_plans_with_the_proposed_figure_but_a_paid_start_never_does(self):
        proposed = {'approved_usd': 0, 'proposed_usd': 3.5}
        self.assertEqual(start_block.figure(proposed, dry_run=True), 3.5)
        self.assertEqual(start_block.figure(proposed), 0)
        self.assertEqual(start_block.figure({'approved_usd': 2.0, 'proposed_usd': 3.5}, dry_run=True), 2.0)
        cmd = start_block.dispatch_command('b', {'replicate': 2, 'task': 't', 'prompt': 'p', 'prompt_sha256': 'h',
                                                 'routers': {'auto-code': proposed}}, 'auto-code', '/tmp')
        self.assertEqual(cmd[cmd.index('--approved-usd') + 1], '0')
        self.assertTrue(any('no approved_usd' in p for p in start_block.check(manifest(routers={'auto-code': proposed}))))

    def test_capture_limits(self):
        self.assertTrue(any('eight' in p for p in start_block.check(manifest(captures={'block_dispatch': ['a/b'] * 9}))))
        self.assertTrue(any('block_dispatch is missing' in p for p in start_block.check(manifest(captures={}))))


class Observed(unittest.TestCase):
    def test_an_error_status_names_the_reason_when_the_response_gives_one(self):
        self.assertEqual(bp.error_status(524, {}), 'HTTP 524 timeout')
        busy = {'error': {'code': 'overloaded', 'retryable': True}}
        self.assertEqual(bp.error_status(503, busy), 'HTTP 503 overloaded')
        self.assertEqual(bp.error_status(502, {'error': 'text'}), 'HTTP 502')
        self.assertTrue(bp.error_status(None, {}).startswith('No response'))

    def test_architect_timeout_has_no_model_and_an_unknown_bill(self):
        o = bp.observed('architect', {'session_id': 'abc', 'exchange_charge_usd': None, 'buyer_cap_usd': 0.42}, {})
        self.assertEqual((o['model'], o['settled_usd'], o['fees_usd'], o['request_id']), (None, None, None, 'abc'))

    def test_architect_receipt_fields(self):
        body = {'model': 'm', 'exchange': {'provider_slug': 'p', 'finish_reason': 'stop', 'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'reasoning_tokens': 2, 'cached_tokens': 0},
                                           'charge': {'total_usd': 0.0, 'fee_usd': 0.0, 'credits_usd': 0.0}}}
        o = bp.observed('architect', {'session_id': 'abc', 'exchange_charge_usd': 0.0}, body)
        self.assertEqual((o['model'], o['provider'], o['input_tokens'], o['reasoning_tokens'], o['settled_usd']), ('m', 'p', 10, 2, 0.0))  # a settled zero is a bill

    def test_openrouter_bill_falls_back_to_usage_cost_and_says_so(self):
        o = bp.observed('jev-router', {'generation_record': None, 'generation_id': 'gen-1'}, {'model': 'x/y', 'usage': {'cost': 0.3}})
        self.assertEqual(o['settled_usd'], 0.3)
        self.assertIn('generation record was not available', o['bill_basis'])
        self.assertIsNone(bp.observed('jev-router', {'generation_record': None}, {})['settled_usd'])


class NeedsRequestTest(unittest.TestCase):
    def test_a_review_request_is_sent_once_and_only_for_an_unreviewed_commit(self):
        g = lambda sha, at: {'user': {'login': 'greptile-apps[bot]'}, 'commit_id': sha, 'submitted_at': at}
        ask = lambda at: {'body': '@greptileai review', 'created_at': at}
        self.assertTrue(bp.needs_request([], [], 'abc'))
        self.assertFalse(bp.needs_request([g('abc', '2026-12-11T01:00:00Z')], [], 'abc'))
        self.assertFalse(bp.needs_request([], [ask('2026-12-11T02:00:00Z')], 'abc'))
        self.assertTrue(bp.needs_request([g('old', '2026-12-11T03:00:00Z')], [ask('2026-12-11T02:00:00Z')], 'abc'))


class RulesProblemTest(unittest.TestCase):
    def test_review_prs_need_the_recorded_rules_file_on_the_baseline(self):
        import hashlib
        body = b'{"effort": "base"}\n'
        sha = hashlib.sha256(body).hexdigest()
        self.assertIsNone(bp.rules_problem(sha, body))
        self.assertIn('no review.config_sha256', bp.rules_problem(None, body))
        self.assertIn('no .greptile/config.json', bp.rules_problem(sha, None))
        self.assertIn('not ' + sha, bp.rules_problem(sha, b'{"effort": "plus"}\n'))



class ReviewBudgetTest(unittest.TestCase):
    def test_greptile_reviews_need_a_credit_figure_from_the_user(self):
        ok = {'credits': 6, 'source': 'User in chat'}
        self.assertIsNone(bp.review_budget_problem(ok, 'base', 6))
        self.assertIsNone(bp.review_budget_problem(ok, 'plus', 2))
        self.assertIn('need 9 credits', bp.review_budget_problem(ok, 'plus', 3))
        self.assertIn('no Greptile approval', bp.review_budget_problem(None, 'base', 1))
        self.assertIn('no Greptile approval', bp.review_budget_problem({'credits': 5, 'source': ''}, 'base', 1))
        self.assertIn('whole-number', bp.review_budget_problem({'credits': 'lots', 'source': 'x'}, 'base', 1))
        self.assertIn('need 10 credits', bp.review_budget_problem({'credits': 9, 'source': 'x'}, 'auto', 1))

class BlindBaselineTest(unittest.TestCase):
    def test_a_review_baseline_may_hold_only_license_production_files_and_rules(self):
        ok = ['.greptile/config.json', 'XARRAY-LICENSE', 'xarray/core/merge.py']
        self.assertIsNone(bp.blind_problem(ok, 'xarray/'))
        self.assertIn('README.md', bp.blind_problem(ok + ['README.md'], 'xarray/'))
        self.assertIn('.github/workflows/review-ledger.yml', bp.blind_problem(ok + ['.github/workflows/review-ledger.yml'], 'xarray/'))
        self.assertIn('tasks/cache.py', bp.blind_problem(ok + ['tasks/cache.py'], 'xarray/'))
        self.assertIn('docs/LICENSE', bp.blind_problem(ok + ['docs/LICENSE'], 'xarray/'))
        self.assertIn('no production file', bp.blind_problem(['.greptile/config.json', 'XARRAY-LICENSE'], 'xarray/'))

    def test_build_blind_keeps_only_license_and_production_files_with_no_history(self):
        import subprocess, tempfile, pathlib
        tmp = pathlib.Path(tempfile.mkdtemp())
        remote, work = tmp / 'remote.git', tmp / 'work'
        git = lambda *a, cwd=work: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(['git', 'init', '-q', '--bare', str(remote)], check=True)
        work.mkdir()
        git('init', '-q'); git('config', 'user.email', 't@t'); git('config', 'user.name', 't')
        for path, text in {'README.md': 'Router evaluation\n', 'PYTEST-LICENSE': 'MIT\n', 'src/_pytest/approx.py': 'x = 1\n',
                           'tasks/cache.py': 'y\n', '.github/workflows/review-ledger.yml': 'z\n'}.items():
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text(text)
        git('add', '-A'); git('commit', '-q', '-m', 'pilot baseline')
        git('remote', 'add', 'origin', str(remote))
        sha = bp.build_blind('HEAD', 'baseline-v2/pytest-1', 'src/', b'{"effort": "base"}\n', repo=work)
        self.assertEqual(git('rev-parse', 'refs/heads/baseline-v2/pytest-1', cwd=remote), sha)
        self.assertEqual(sorted(bp.tree_paths(sha, work)), ['.greptile/config.json', 'PYTEST-LICENSE', 'src/_pytest/approx.py'])
        self.assertEqual(git('rev-list', '--count', sha), '1')
        self.assertEqual(git('show', f'{sha}:src/_pytest/approx.py'), 'x = 1')
        self.assertEqual(git('show', f'{sha}:.greptile/config.json'), '{"effort": "base"}')


if __name__ == '__main__':
    unittest.main()
