"""Export complete study tables after all frozen native confirmation cells finish.

Post hoc reporting only. No application import, selection change, native call or
new statistical hypothesis test. The raw bank, trajectories and meter are inputs.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import statistics

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def write_csv(path, rows):
    rows = list(rows)
    fields = sorted({key for row in rows for key in row})
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def number(row, field):
    return float(row.get(field) or 0)


def main():
    protocol = read(ROOT / 'EFFECTIVE_PROTOCOL.json')
    bank = read(ROOT / 'NATIVE_BANK.json')
    output = ROOT / 'results'
    output.mkdir(exist_ok=True)
    with (ROOT / 'replay_results/TRAJECTORY_METRICS.csv').open(newline='', encoding='utf-8') as handle:
        metrics = list(csv.DictReader(handle))
    assert len(metrics) == protocol['replay']['expected_primary_trajectories']
    case_ids = {case['case_id'] for case in bank['cases']}
    live = []
    native_rows = []
    for cid in sorted(case_ids):
        for method in protocol['fresh_confirmation']['methods']:
            folder = ROOT / 'fresh_confirmation' / cid / method
            trajectory = read(folder / 'TRAJECTORY.json')
            stability = read(folder / 'STABILITY.json')
            assert stability['all_selected_contract_outcomes_match_bank']
            totals = trajectory['metrics']['totals']
            observations = [json.loads(line) for line in (folder / 'ACTUAL_OBSERVATIONS.jsonl').read_text(encoding='utf-8').splitlines()]
            assert trajectory['identity']['case_id'] == cid and trajectory['identity']['method'] == method
            assert trajectory['budget'] == protocol['fresh_confirmation']['native_request_budget_multiplier'] * len(next(case['task_ids'] for case in bank['cases'] if case['case_id'] == cid))
            assert len(trajectory['live_observations']) == len(observations)
            assert all(a['operation_id'] == b['operation_id'] and a['record'] == b['record']
                       for a, b in zip(observations, trajectory['live_observations']))
            assert trajectory['live_callback_calls'] == len(observations) == stability['observation_count']
            assert len(observations) <= trajectory['budget']
            row = {**trajectory['identity'], **totals,
                   **{'cost_' + key: value for key, value in trajectory['costs'].items()},
                   'physical_calls': len(observations),
                   'matching_bank_observations': stability['matching_observations'],
                   'unused_request_budget': trajectory['budget'] - len(observations),
                   'missed_fault_introductions': totals['fault_introductions'] - totals['detected_fault_introductions']}
            live.append(row)
            native_rows.extend(observation['record'] for observation in observations)
    assert len(live) == 18
    bank_rows = bank['records']
    assert len(bank_rows) == 264
    ledger_path = ROOT / 'METER/NATIVE_LEDGER.jsonl'
    ledger = [json.loads(line) for line in ledger_path.read_text(encoding='utf-8').splitlines()]
    reserved = {row['dispatch_id']: row for row in ledger if row['event'] == 'RESERVED'}
    settled = {row['dispatch_id']: row for row in ledger if row['event'] == 'SETTLED'}
    assert len(reserved) == sum(row['event'] == 'RESERVED' for row in ledger)
    assert len(settled) == sum(row['event'] == 'SETTLED' for row in ledger)
    assert len(reserved) == len(settled) == len(bank_rows) + len(native_rows)
    assert set(reserved) == set(settled)
    assert all(not row['timed_out'] and row['return_code'] == 0 for row in settled.values())
    assert {row['root_dispatch_id'] for row in bank_rows + native_rows} == set(reserved)
    assert len(reserved) <= protocol['resources']['maximum_target_native_attempts_phase']
    assert all(n <= protocol['resources']['maximum_target_attempts_per_case']
               for n in Counter(row['case_id'] for row in reserved.values()).values())
    for record in bank_rows + native_rows:
        reservation = reserved[record['root_dispatch_id']]
        settlement = settled[record['root_dispatch_id']]
        assert (reservation['case_id'], reservation['state'], reservation['task_id'], reservation['pass_index']) == (record['case_id'], record['state'], record['task_id'], record['pass_index'])
        assert settlement['reservation_event_sha256'] == reservation['event_sha256']
        assert record['root_settlement_sha256'] == settlement['event_sha256']
    case_rows = []
    for cid in sorted(case_ids):
        records = [row for row in bank_rows if row['case_id'] == cid]
        live_records = [row for row in native_rows if row['case_id'] == cid]
        task_ids = {row['task_id'] for row in records}
        affected = {row['task_id'] for row in records if not row['contract_pass']}
        assert len(records) == len(task_ids) * 6
        assert all(row['state'] == 'buggy' for row in records if not row['contract_pass'])
        case_rows.append({'case_id': cid, 'codebase': next(case['codebase'] for case in bank['cases'] if case['case_id'] == cid),
            'tasks': len(task_ids), 'affected_variants': len(affected), 'unaffected_tasks': len(task_ids - affected),
            'bank_physical_calls': len(records), 'bank_contract_failures': sum(not row['contract_pass'] for row in records),
            'bank_contract_passes': sum(row['contract_pass'] for row in records),
            'fresh_physical_calls': len(live_records), 'total_physical_calls': len(records) + len(live_records),
            'fresh_matching_bank_outcomes': len(live_records), 'native_attempt_cap': 300})
    write_csv(output / 'CASE_NATIVE_EVIDENCE.csv', case_rows)
    write_csv(output / 'FRESH_POLICY_CONFIRMATION.csv', live)
    fresh_groups = defaultdict(list)
    for row in live:
        fresh_groups[(row['codebase'], row['method'])].append(row)
    aggregate_fields = ('physical_calls', 'cost_profile_requests', 'cost_selected_requests',
                        'detected_true_regressions', 'reference_regression_opportunities',
                        'detected_fault_introductions', 'fault_introductions',
                        'missed_reference_regressions', 'missed_fault_introductions',
                        'distinct_case_detected', 'reference_discordant_alarms',
                        'cost_total_recorded_warm_component_seconds',
                        'cost_total_recorded_cold_component_seconds')
    write_csv(output / 'FRESH_CODEBASE_METHOD_SUMMARY.csv',
        [{'codebase': codebase, 'method': method, 'distinct_cases': len(rows),
          **{'sum_' + name: sum(float(row.get(name) or 0) for row in rows) for name in aggregate_fields},
          'scope': 'Counts and instrumented component sums within codebase; repeated introductions are not new faults.'}
         for (codebase, method), rows in sorted(fresh_groups.items())])
    # Preserve absolute counts and normalized case means. Conditions are authored,
    # equally weighted descriptive grid cells, not a distribution of field changes.
    grouped = defaultdict(list)
    for row in metrics:
        grouped[(row['case_id'], row['codebase'], row['frame'], row['method'])].append(row)
    fields = ['detected_true_regressions', 'missed_reference_regressions', 'detected_fault_introductions',
              'reference_discordant_alarms', 'repair_alarms', 'operational_false_failures', 'operational_false_passes',
              'cost_native_requests', 'cost_profile_requests', 'cost_selected_requests', 'cost_raw_endpoint_cache_hits',
              'cost_feature_seconds', 'cost_checker_seconds', 'cost_decision_processing_elapsed_seconds',
              'cost_profile_estimator_processing_elapsed_seconds', 'cost_feedback_processing_elapsed_seconds',
              'cost_endpoint_cache_processing_elapsed_seconds', 'cost_operational_mask_processing_elapsed_seconds',
              'cost_measured_native_entry_setup_seconds', 'cost_measured_native_startup_seconds',
              'cost_total_recorded_warm_component_seconds', 'cost_total_recorded_cold_component_seconds',
              'cost_censored_operations']
    case_means = []
    for (cid, codebase, frame, method), rows in sorted(grouped.items()):
        row = {'case_id': cid, 'codebase': codebase, 'frame': frame, 'method': method,
               'grid_cells': len(rows), **{'mean_' + key: statistics.fmean(number(r, key) for r in rows) for key in fields}}
        row.update(mean_pair_recall=statistics.fmean(number(r, 'detected_true_regressions') / number(r, 'reference_regression_opportunities') for r in rows),
                   mean_introduction_recall=statistics.fmean(number(r, 'detected_fault_introductions') / number(r, 'fault_introductions') for r in rows),
                   mean_case_once_detection=statistics.fmean(number(r, 'distinct_case_detected') for r in rows),
                   mean_missed_fault_introductions=statistics.fmean(number(r, 'fault_introductions') - number(r, 'detected_fault_introductions') for r in rows))
        case_means.append(row)
    write_csv(output / 'CASE_OUTCOMES_AND_COMPLETE_COSTS.csv', case_means)
    code_groups = defaultdict(list)
    for row in case_means:
        code_groups[(row['codebase'], row['frame'], row['method'])].append(row)
    code_means = []
    mean_fields = [key for key in case_means[0] if key.startswith('mean_')]
    for (codebase, frame, method), rows in sorted(code_groups.items()):
        code_means.append({'codebase': codebase, 'frame': frame, 'method': method, 'distinct_cases': len(rows),
                           **{key: statistics.fmean(row[key] for row in rows) for key in mean_fields}})
    write_csv(output / 'CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv', code_means)
    physical = []
    for group in ('bank', 'confirmation'):
        source = bank_rows if group == 'bank' else native_rows
        for codebase in ('vanna', 'haystack', 'rasa'):
            code_cases = {case['case_id'] for case in bank['cases'] if case['codebase'] == codebase}
            rows = [row for row in source if row['case_id'] in code_cases]
            physical.append({'phase': group, 'codebase': codebase, 'physical_calls': len(rows),
                'scope': 'controller_seconds is overlapping parent dispatch wall time; do not add it to child native/checker components.',
                **{'sum_' + key: sum(float(row.get(key) or 0) for row in rows) for key in
                   ('elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds', 'startup_seconds',
                    'feature_seconds', 'checker_seconds', 'controller_seconds')}})
    write_csv(output / 'PHYSICAL_COLLECTION_COMPONENTS.csv', physical)
    exact = [row for row in metrics if row['judgment_channel'] == 'exact']
    assert all(number(row, 'reference_discordant_alarms') == 0 for row in exact)
    summary = {'status': 'COMPLETE_FROZEN_SIX_CASE_COMPARISON_AND_NATIVE_CONFIRMATION',
        'completed_at_utc': datetime.now(timezone.utc).isoformat(),
        'distinct_new_faults': 6, 'codebases': 3, 'tasks': sum(row['tasks'] for row in case_rows),
        'affected_task_variants': sum(row['affected_variants'] for row in case_rows),
        'bank_observations': len(bank_rows), 'bank_contract_failures': sum(not row['contract_pass'] for row in bank_rows),
        'bank_contract_passes': sum(row['contract_pass'] for row in bank_rows),
        'fresh_policy_cells': len(live), 'fresh_actual_observations': len(native_rows),
        'total_actual_native_observations': len(reserved), 'physical_attempts_pending': 0,
        'native_timeouts_or_startup_failures': 0,
        'all_fresh_selected_outcomes_match_bank': True,
        'replay_trajectories': len(metrics), 'replay_decisions': sum(int(row['episodes']) for row in metrics),
        'new_native_calls_by_replay_analysis_or_reporting': 0,
        'new_llm_generations': 0, 'paid_provider_calls': 0, 'learned_model_downloads': 0,
        'ledger_sha256': hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
        'exact_checker_discordant_alarms': 0,
        'new_faults_are_not_unseen_application_validation': True,
        'physical_controller_wall_overlaps_child_components': True,
        'prior_four_case_results_pooled_into_this_protocol': False,
        'scope': 'Six known upstream faults, source-informed subsystem/workflow suites, authored recurrences, contract reference; condition averages are descriptive.'}
    dump(output / 'STUDY_COMPLETION.json', summary)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
