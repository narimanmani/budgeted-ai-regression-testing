"""Bounded structural, leakage and hard-cost tests using synthetic data only."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('v13_engine_tested', Path(__file__).with_name('replay.py'))
engine = importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)


def toy_bank(sizes=(3, 5)):
    data = {'schema_version': 'v13-independent-case-bank-1', 'cases': [], 'records': []}
    for index, n in enumerate(sizes):
        cid = 'CASE' + str(index); tasks = ['T' + str(i) for i in range(n)]
        token = 'code:src/application.py/changed_function'
        data['cases'].append({'case_id': cid, 'codebase': 'SUBJECT' + str(index), 'task_ids': tasks,
            'states': {s: {'state_digest': engine.digest([cid, s]), 'changed_tokens': [token]}
                       for s in ('fixed', 'buggy')}, 'changed_tokens': [token], 'common_setup_seconds': .1})
        for state in ('fixed', 'buggy'):
            for task in tasks:
                for p in (0, 1, 2):
                    identity = [cid, state, task, p]
                    data['records'].append({'record_id': engine.digest(identity), 'case_id': cid,
                        'task_id': task, 'state': state, 'pass_index': p,
                        'contract_pass': not (state == 'buggy' and task == 'T1'),
                        'elapsed_seconds': .01 + .002 * tasks.index(task),
                        'native_setup_seconds': .001, 'startup_seconds': .1,
                        'checker_seconds': .0001, 'feature_seconds': .0002,
                        'observed_dependency_tokens': [token] if task in ('T1', 'T2') else ['code:src/application.py/control'],
                        'raw_sha256': engine.digest(['raw', *identity]),
                        'receipt_sha256': engine.digest(['receipt', *identity]), 'raw_relative_path': 'data/result.json'})
    return data


class StructuralTests(unittest.TestCase):
    def setUp(self):
        self.data = toy_bank(); self.bank = engine.BankIndex(self.data); self.protocol = engine.default_protocol()

    def run_case(self, **kwargs):
        return engine.run_trajectory(self.bank, self.protocol, case_id='CASE0', method='CG1', **kwargs)

    def test_arbitrary_cases_and_catalog_sizes(self):
        self.assertEqual(len(self.bank.cases), 2)
        self.assertEqual(self.bank.raw_count, (3 + 5) * 2 * 3)

    def test_missing_factorial_cell_rejected(self):
        self.data['records'].pop()
        with self.assertRaises(engine.ReplayProtocolError): engine.BankIndex(self.data)

    def test_duplicate_record_rejected(self):
        self.data['records'].append(deepcopy(self.data['records'][0]))
        with self.assertRaises(engine.ReplayProtocolError): engine.BankIndex(self.data)

    def test_profile_view_excludes_reference_and_future_metadata(self):
        row = self.bank.record('CASE0', 'fixed', 'T0', 0)
        view = self.bank.public_profile(row)
        self.assertNotIn('contract_pass', view); self.assertNotIn('raw_relative_path', view)
        self.assertNotIn('checker_seconds', view); self.assertNotIn('state', view)

    def test_all_methods_obey_primary_budget(self):
        for method in engine.METHODS:
            for reuse in ('exact_paid', 'none'):
                tr = engine.run_trajectory(self.bank, self.protocol, case_id='CASE0', method=method,
                                          endpoint_reuse=reuse, budget_level=0)
                self.assertLessEqual(tr['costs'].get('native_requests', 0), tr['budget'])

    def test_profile_native_acquisition_is_charged(self):
        tr = self.run_case(episodes=2, budget_override=24, endpoint_reuse='none')
        self.assertEqual(tr['costs']['profile_requests'], 18)
        self.assertEqual(sum(e['acquisition']['fresh_native_requests'] for e in tr['episodes']), 18)

    def test_reuse_permissions_also_help_simple_retesting(self):
        values = []
        for reuse in ('none', 'exact_paid'):
            values.append(engine.run_trajectory(self.bank, self.protocol, case_id='CASE0',
                method='budgeted_retest_all', endpoint_reuse=reuse, episodes=4, budget_override=24))
        self.assertLess(values[1]['costs']['native_requests'], values[0]['costs']['native_requests'])
        self.assertGreater(values[1]['costs']['raw_endpoint_cache_hits'], 0)
        self.assertEqual(values[1]['metrics']['totals']['detected_true_regressions'],
                         values[0]['metrics']['totals']['detected_true_regressions'])

    def test_paid_profile_outputs_are_opaque_but_reusable(self):
        tr = self.run_case(episodes=2, budget_override=24, endpoint_reuse='exact_paid')
        self.assertGreater(tr['costs']['raw_endpoint_cache_hits'], 0)
        self.assertTrue(all('reference_pass' not in e['predecision'] for e in tr['episodes']))
        self.assertGreater(tr['costs']['checker_seconds'], 0)

    def test_original_policy_hash_remains_pinned(self):
        self.assertEqual(engine.file_digest(Path(__file__).with_name('original_cg1.py')), engine.GUIDANCE_SHA256)

    def test_no_future_truth_or_latency_in_first_decision(self):
        a = self.run_case(frame='duration_warm', episodes=2, budget_override=2.0)
        changed = deepcopy(self.data)
        for row in changed['records']:
            if row['state'] == 'buggy':
                row['elapsed_seconds'] *= 25; row['contract_pass'] = not row['contract_pass']
        b = engine.run_trajectory(engine.BankIndex(changed), self.protocol, case_id='CASE0', method='CG1',
                                  frame='duration_warm', episodes=2, budget_override=2.0)
        self.assertEqual(a['episodes'][0]['predecision']['input_sha256'], b['episodes'][0]['predecision']['input_sha256'])

    def test_current_and_feedback_noise_share_one_potential_mask(self):
        tr = self.run_case(episodes=2, budget_override=50, judgment_channel='noisy_current_and_feedback')
        for episode in tr['episodes']:
            for pair in episode['selected_pairs']:
                for endpoint in pair['endpoints']:
                    self.assertEqual(endpoint['current_pass'], endpoint['feedback_pass'])

    def test_feedback_only_noise_does_not_corrupt_current_contract(self):
        tr = self.run_case(episodes=2, budget_override=50, judgment_channel='noisy_feedback_exact_current')
        for episode in tr['episodes']:
            for pair in episode['selected_pairs']:
                for endpoint in pair['endpoints']:
                    self.assertEqual(endpoint['current_pass'], endpoint['reference_pass'])

    def test_hard_duration_censors_late_work(self):
        tr = self.run_case(frame='duration_cold', episodes=2, budget_override=.05)
        self.assertLessEqual(tr['costs']['budget_charged_seconds'], .05 + 1e-12)
        self.assertGreater(tr['costs']['censored_operations'], 0)
        self.assertEqual(tr['metrics']['totals'].get('detected_true_regressions', 0), 0)

    def test_recorded_processing_reconstructs_duration_result(self):
        a = self.run_case(frame='duration_warm', episodes=2, budget_override=2.0)
        b = self.run_case(frame='duration_warm', episodes=2, budget_override=2.0, recorded_processing=a['processing_measurements'])
        self.assertEqual(a['costs'], b['costs']); self.assertEqual(a['metrics'], b['metrics'])

    def test_live_callback_follows_selected_schedule(self):
        calls = []
        def callback(cid, state, task, p, purpose, operation_id):
            calls.append((cid, state, task, p, purpose, operation_id))
            return self.bank.record(cid, state, task, p)
        tr = self.run_case(episodes=4, budget_override=24, endpoint_reuse='none', native_callback=callback)
        self.assertEqual(len(calls), tr['costs']['native_requests'])
        self.assertEqual(len(calls), len(tr['live_reserved_operation_log']))
        self.assertEqual(len({x[-1] for x in calls}), len(calls))
        self.assertTrue(all(r['reserved_before_callback'] for r in tr['live_reserved_operation_log']))

    def test_foreign_history_is_rejected(self):
        bad = {'source': 'own_observed_paired_execution', 'trajectory_id': 'foreign', 'task_id': 'T1',
               'episode_index': 0, 'selected': True, 'timely': True, 'old_primary_pass': True,
               'new_primary_pass': False, 'changed_tokens': ['code:src/application.py/changed_function'],
               'receipt_sha256': engine.digest('old')}
        with self.assertRaises(self.bank.guidance.GuidanceProtocolError):
            engine.choose(self.bank.guidance, method='profile_free_history', tasks=['T1'], costs={}, impact=None,
                history=[bad], trajectory_id='own', block_id='block', episode=1,
                changed=['code:src/application.py/changed_function'], pair_limit=1, ranking_seed=1, case_id='CASE0')

    def test_nonhistory_methods_do_not_consume_or_log_history(self):
        for method in ('budgeted_retest_all', 'seeded_random', 'cost_only', 'impact_only'):
            tr = engine.run_trajectory(self.bank, self.protocol, case_id='CASE0', method=method,
                                       episodes=4, budget_override=60)
            self.assertEqual(tr['costs'].get('feedback_processing_elapsed_seconds', 0), 0)
            self.assertTrue(all(row['predecision']['history_event_count_before'] == 0 for row in tr['episodes']))

    def test_cleanup_is_an_exclusive_warm_native_component(self):
        row = deepcopy(self.data['records'][0]); row['native_cleanup_seconds'] = .037
        self.assertAlmostEqual(engine.native_cost(row), row['elapsed_seconds'] + row['native_setup_seconds'] + .037)
        self.assertAlmostEqual(engine.native_cost(row, True), engine.native_cost(row) + row['startup_seconds'])

    def test_processing_tape_input_mutation_is_rejected(self):
        path = Path(__file__).with_name('verify_saved.py')
        spec = importlib.util.spec_from_file_location('v13_test_saved_verifier', path)
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        tr = self.run_case(episodes=2, budget_override=24)
        altered = deepcopy(tr); key = next(iter(altered['processing_measurements']))
        altered['processing_measurements'][key] += .001
        with self.assertRaises(verifier.engine.ReplayProtocolError): verifier.reconstruct(altered, verifier.engine.BankIndex(self.data), self.protocol)


if __name__ == '__main__':
    unittest.main()
