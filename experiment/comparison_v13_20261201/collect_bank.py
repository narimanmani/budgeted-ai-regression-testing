"""Collect a precommitted owner bank through the root physical native meter.

Task/state order is a fixed seeded hash permutation within each native pass.
Existing successful cells are preserved; failed cells are never auto-retried.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner', required=True, choices=('vanna', 'haystack_rasa'))
    args = parser.parse_args()
    native = runpy.run_path(str(ROOT / 'native.py'))['Dispatcher']()
    ready = read(ROOT / 'READY_FREEZE.json')
    cases = [entry for entry in ready['case_catalog'].values() if entry['owner'] == args.owner]
    data = read(ROOT / args.owner / ('SUITES.json' if args.owner == 'vanna' else 'CATALOG.json'))
    definitions = list(data['cases'].values()) if isinstance(data['cases'], dict) else data['cases']
    private = {entry['case_id']: {task['task_id']: task for task in entry['tasks']} for entry in definitions}
    output = ROOT / ('BANK_RECORDS_' + args.owner + '.jsonl')
    previous = [json.loads(line) for line in output.read_text(encoding='utf-8').splitlines()] if output.exists() else []
    seen = {(row['case_id'], row['task_id'], row['state'], row['pass_index']) for row in previous}
    if len(seen) != len(previous):
        raise ValueError('Duplicate already collected cells')
    native.check_owner(args.owner, True)
    for p in (0, 1, 2):
        schedule = [(case['case_id'], task, state) for case in cases
                    for task in case['task_ids'] for state in ('fixed', 'buggy')]
        schedule.sort(key=lambda item: key([20261201, 'bank-order', args.owner, p, *item]))
        for case_id, task_id, state in schedule:
            if (case_id, task_id, state, p) in seen:
                continue
            operation = 'bank:' + case_id + ':' + task_id + ':' + state + ':p' + str(p)
            row = native.run(case_id, task_id, state, p, purpose='bank',
                collection_phase='bank', operation_id=operation)
            with output.open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(row, sort_keys=True) + '\n')
                handle.flush()
            task = private[case_id][task_id]
            if 'expected_buggy_pass' in task:
                expected = True if state == 'fixed' else task['expected_buggy_pass']
            else:
                expected = not (state == 'buggy' and task['reference_role'] == 'affected')
            print(json.dumps({'case_id': case_id, 'task_id': task_id, 'state': state,
                'pass_index': p, 'contract_pass': row['contract_pass'],
                'expected_contract_pass': expected, 'dispatch_id': row['root_dispatch_id']}), flush=True)
            if row['contract_pass'] != expected:
                raise RuntimeError('Retained unexpected contract outcome; source/hypothesis review is required')
            seen.add((case_id, task_id, state, p))
    native.check_owner(args.owner, True)
    final = {'completed_at_utc': datetime.now(timezone.utc).isoformat(), 'owner': args.owner,
        'bank_records': len([row for row in seen if row[0] in {case['case_id'] for case in cases}]),
        'new_model_or_paid_provider_calls': 0, 'status': 'COMPLETE_NATIVE_BANK_PENDING_INDEPENDENT_AUDIT'}
    target = ROOT / ('BANK_COMPLETION_' + args.owner + '.json')
    with target.open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(final, indent=2, sort_keys=True) + '\n')
    print(json.dumps(final), flush=True)


if __name__ == '__main__':
    main()
