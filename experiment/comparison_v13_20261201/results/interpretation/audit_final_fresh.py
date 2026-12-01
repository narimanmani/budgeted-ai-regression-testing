"""Independent post hoc arithmetic/binding audit of the complete fresh bridge.

Reads saved records only; no application imports or native/model dispatch.
The frozen sealed scheduler is also reconstructed for all18 fresh cells.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import math
import runpy

PHASE = Path(__file__).resolve().parents[3] / 'experiment/comparison_v13_20261201'
OUTPUT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def csv_read(name):
    with (PHASE / 'results' / name).open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def equal(actual, expected, label):
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        assert math.isclose(float(actual or 0), expected, rel_tol=1e-12, abs_tol=1e-12), (label, actual, expected)
    elif isinstance(expected, bool):
        assert str(actual).lower() == str(expected).lower(), (label, actual, expected)
    else:
        assert actual == expected, (label, actual, expected)


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def independent_metrics(trajectory, bank_rows, task_ids):
    totals = Counter(); per_episode = []
    cid = trajectory['identity']['case_id']; p = trajectory['identity']['native_pass']
    for episode in trajectory['episodes']:
        old_state = episode['old_state']; new_state = episode['new_state']
        opportunities = sum(bank_rows[(cid, old_state, task, p)]['contract_pass'] and
                            not bank_rows[(cid, new_state, task, p)]['contract_pass'] for task in task_ids)
        pairs = episode['selected_pairs']
        endpoints = [endpoint for pair in pairs for endpoint in pair['endpoints']]
        regression_flags = [pair['endpoints'][0]['reference_pass'] and not pair['endpoints'][1]['reference_pass'] for pair in pairs]
        alarm_flags = [pair['endpoints'][0]['current_pass'] and not pair['endpoints'][1]['current_pass'] for pair in pairs]
        recognized = sum(regression and alarm for regression, alarm in zip(regression_flags, alarm_flags))
        row = dict(reference_regression_opportunities=opportunities,
                   fault_introductions=int(episode['direction'] == 'fault'),
                   revealing_fault_introductions=int(opportunities > 0), selected_pairs=len(pairs),
                   selected_true_regressions=sum(regression_flags), detected_true_regressions=recognized,
                   reference_discordant_alarms=sum(alarm and not regression for regression, alarm in zip(regression_flags, alarm_flags)),
                   repair_alarms=sum(alarm and not pair['endpoints'][0]['reference_pass'] and pair['endpoints'][1]['reference_pass'] for pair, alarm in zip(pairs, alarm_flags)),
                   selected_nonregression_pairs=len(pairs) - sum(regression_flags), endpoint_judgments=len(endpoints),
                   operational_false_failures=sum(endpoint['reference_pass'] and not endpoint['current_pass'] for endpoint in endpoints),
                   operational_false_passes=sum(not endpoint['reference_pass'] and endpoint['current_pass'] for endpoint in endpoints),
                   detected_fault_introductions=int(recognized > 0), missed_reference_regressions=opportunities - recognized)
        assert {'episode_index': episode['episode_index'], **row} == trajectory['metrics']['per_episode'][episode['episode_index'] - 1]
        for pair in pairs:
            assert len(pair['endpoints']) == 2
            for endpoint in pair['endpoints']:
                assert endpoint['current_pass'] == endpoint['feedback_pass'] == endpoint['reference_pass']
                assert endpoint['reference_pass'] == bank_rows[(cid, endpoint['state'], pair['task_id'], p)]['contract_pass']
        totals.update(row); per_episode.append(row)
    totals['distinct_case_detected'] = int(totals['detected_true_regressions'] > 0)
    assert dict(totals) == trajectory['metrics']['totals']
    return dict(totals)


def main():
    protocol = read(PHASE / 'EFFECTIVE_PROTOCOL.json')
    bank_data = read(PHASE / 'NATIVE_BANK.json')
    bank_rows = {(r['case_id'], r['state'], r['task_id'], r['pass_index']): r for r in bank_data['records']}
    helper = runpy.run_path(str(PHASE / 'verify_artifact.py'))
    sealed = runpy.run_path(str(PHASE / 'engine/verify_saved.py'))
    bank = sealed['engine'].BankIndex(bank_data)
    reserved, settled = helper['validate_ledger'](lines(PHASE / 'METER/NATIVE_LEDGER.jsonl'), protocol)
    exported = {(r['case_id'], r['method']): r for r in csv_read('FRESH_POLICY_CONFIRMATION.csv')}
    assert len(exported) == 18
    fresh_ids = set(); actual_by_case = defaultdict(list); cell_rows = []; input_hashes = {}
    all_rows = []
    for case in bank_data['cases']:
        cid = case['case_id']; n = len(case['task_ids'])
        for method in protocol['fresh_confirmation']['methods']:
            folder = PHASE / 'fresh_confirmation' / cid / method
            for name in ('TRAJECTORY.json', 'STABILITY.json', 'ACTUAL_OBSERVATIONS.jsonl'):
                path = folder / name; input_hashes[path.relative_to(PHASE).as_posix()] = sha(path)
            trajectory = read(folder / 'TRAJECTORY.json'); stability = read(folder / 'STABILITY.json')
            observations = lines(folder / 'ACTUAL_OBSERVATIONS.jsonl')
            helper['validate_fresh_cell'](cid, method, bank, protocol, trajectory, stability, observations, reserved, settled, fresh_ids)
            sealed['reconstruct'](trajectory, bank, protocol)
            totals = independent_metrics(trajectory, bank_rows, case['task_ids'])
            records = [o['record'] for o in observations]
            actual_by_case[cid].extend(records); all_rows.extend(records)
            calls = Counter(o['purpose'] for o in observations)
            assert set(calls) <= {'profile', 'selected'}
            assert len(observations) == trajectory['costs']['native_requests'] == 8 * n
            assert trajectory['costs'].get('profile_requests', 0) == calls['profile']
            assert trajectory['costs'].get('selected_requests', 0) == calls['selected']
            events = [e for episode in trajectory['episodes'] for e in episode['cost_events']]
            assert sum(e['native_request'] for e in events) == len(records)
            assert all(e['completed_before_deadline'] for e in events)
            cost = trajectory['costs']
            event_sums = defaultdict(float)
            for event in events:
                event_sums[event['kind'] + '_seconds'] += event['recorded_seconds']
            for key, value in event_sums.items():
                equal(cost[key], value, cid + '/' + method + '/' + key)
            native = lambda row: sum(float(row.get(k) or 0) for k in ('elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds'))
            for purpose in ('profile', 'selected'):
                equal(cost.get(purpose + '_seconds', 0), sum(native(o['record']) for o in observations if o['purpose'] == purpose), purpose)
            raw_native = sum(native(row) for row in records)
            raw_startup = sum(row['startup_seconds'] for row in records)
            consumed_feature = sum(o['record']['feature_seconds'] for o in observations if o['purpose'] == 'profile')
            consumed_checker = sum(o['record']['checker_seconds'] for o in observations if o['purpose'] == 'selected')
            processing = sum(trajectory['processing_measurements'].values())
            equal(cost['measured_native_entry_setup_seconds'], raw_native, 'native')
            equal(cost['measured_native_startup_seconds'], raw_startup, 'startup')
            equal(cost.get('feature_seconds', 0), consumed_feature, 'feature')
            equal(cost['checker_seconds'], consumed_checker, 'checker')
            warm = raw_native + consumed_feature + consumed_checker + processing
            equal(cost['total_recorded_warm_component_seconds'], warm, 'warm')
            equal(cost['total_recorded_cold_component_seconds'], warm + raw_startup, 'cold')
            equal(cost['budget_charged_seconds'], sum(e['charged_seconds'] for e in events), 'charged')
            expected = {**trajectory['identity'], **totals, **{'cost_' + k: v for k, v in cost.items()},
                        'physical_calls': len(records), 'matching_bank_observations': len(records), 'unused_request_budget': 0,
                        'missed_fault_introductions': totals['fault_introductions'] - totals['detected_fault_introductions']}
            row = exported[(cid, method)]
            for key, value in expected.items():
                equal(row[key], value, cid + '/' + method + '/' + key)
            assert set(row) == set().union(*(set(r) for r in exported.values()))
            cell_rows.append(dict(case_id=cid, codebase=case['codebase'], method=method, physical_calls=len(records),
                                  profile_calls=calls['profile'], selected_calls=calls['selected'],
                                  pairs=totals['detected_true_regressions'], opportunities=totals['reference_regression_opportunities'],
                                  introductions=totals['detected_fault_introductions'], cases=totals['distinct_case_detected'],
                                  alarms=totals['reference_discordant_alarms'], warm_seconds=warm, cold_seconds=warm + raw_startup))
    assert len(fresh_ids) == len(all_rows) == 1056
    assert len(reserved) == len(settled) == 1320
    assert set(reserved) == fresh_ids | {r['root_dispatch_id'] for r in bank_data['records']}
    group_export = csv_read('FRESH_CODEBASE_METHOD_SUMMARY.csv')
    assert len(group_export) == 9
    for row in group_export:
        grouped = [r for r in exported.values() if r['codebase'] == row['codebase'] and r['method'] == row['method']]
        equal(row['distinct_cases'], len(grouped), 'codebase case count')
        for key, value in row.items():
            if key.startswith('sum_'):
                equal(value, sum(float(r.get(key[4:]) or 0) for r in grouped), key)
    for row in csv_read('CASE_NATIVE_EVIDENCE.csv'):
        cid = row['case_id']; bank_records = [r for r in bank_data['records'] if r['case_id'] == cid]
        fresh_records = actual_by_case[cid]
        for key, expected in {'bank_physical_calls': len(bank_records), 'fresh_physical_calls': len(fresh_records),
                              'total_physical_calls': len(bank_records) + len(fresh_records),
                              'fresh_matching_bank_outcomes': len(fresh_records)}.items():
            equal(row[key], expected, key)
        assert len(bank_records) + len(fresh_records) <= protocol['resources']['maximum_target_attempts_per_case']
    for row in csv_read('PHYSICAL_COLLECTION_COMPONENTS.csv'):
        ids = {c['case_id'] for c in bank_data['cases'] if c['codebase'] == row['codebase']}
        records = [r for r in (all_rows if row['phase'] == 'confirmation' else bank_data['records']) if r['case_id'] in ids]
        equal(row['physical_calls'], len(records), 'physical codebase calls')
        for key, value in row.items():
            if key.startswith('sum_'):
                equal(value, sum(float(r.get(key[4:]) or 0) for r in records), key)
    completion = read(PHASE / 'results/STUDY_COMPLETION.json')
    assert completion['fresh_policy_cells'] == 18 and completion['fresh_actual_observations'] == 1056
    assert completion['total_actual_native_observations'] == 1320 and completion['physical_attempts_pending'] == 0
    assert completion['ledger_sha256'] == sha(PHASE / 'METER/NATIVE_LEDGER.jsonl')
    methods = []
    for method in protocol['fresh_confirmation']['methods']:
        rows = [r for r in cell_rows if r['method'] == method]
        methods.append({'method': method, **{key: sum(r[key] for r in rows) for key in cell_rows[0] if key not in ('case_id', 'codebase', 'method')}})
    write_csv(OUTPUT / 'FINAL_FRESH_INDEPENDENT_CELL_ARITHMETIC.csv', cell_rows)
    write_csv(OUTPUT / 'FINAL_FRESH_METHOD_TOTALS.csv', methods)
    result = {'status': 'PASS_ALL18_FRESH_BINDINGS_BUDGETS_ARITHMETIC_AND_EXPORTS',
              'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'fresh_cells_reconstructed_with_sealed_measurements': 18,
              'fresh_physical_observations_checked': len(all_rows), 'all_physical_reservations_and_settlements': len(reserved),
              'physical_attempts_by_case': dict(Counter(r['case_id'] for r in reserved.values())),
              'physical_phase_cap': protocol['resources']['maximum_target_native_attempts_phase'],
              'physical_case_cap': protocol['resources']['maximum_target_attempts_per_case'],
              'fresh_method_totals': methods, 'codebase_method_aggregate_rows_verified': len(group_export),
              'independent_checks': ['selected endpoint and bank opportunity arithmetic', 'raw observation and reservation/settlement bindings',
                                     'all cost events versus consumed observation components and sealed processing tapes',
                                     'fresh cell and codebase export fields', 'per-case physical and per-phase component exports',
                                     'matched per-case request budgets and case/phase physical caps', 'all18 sealed scheduler reconstructions'],
              'source_and_export_hashes': {**input_hashes,
                  **{p.relative_to(PHASE).as_posix(): sha(p) for p in (PHASE / 'results').glob('*.csv')},
                  'reporting/finalize_study.py': sha(PHASE / 'reporting/finalize_study.py'),
                  'reporting/write_results.py': sha(PHASE / 'reporting/write_results.py')},
              'new_native_model_calls': 0, 'full_gzip_stream_read': False,
              'scope': 'Saved fresh bridge and export correctness; not unseen application validation or a proof of scientific generalization.'}
    (OUTPUT / 'FINAL_FRESH_AUDIT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'source_and_export_hashes'}, indent=2))


if __name__ == '__main__':
    main()
