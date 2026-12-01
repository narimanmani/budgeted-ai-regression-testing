"""Fresh short native policy confirmation, fixed before bank collection.

Every callback executes a new task through the physical root meter. Native
bank outcomes are used only for post-trajectory opportunity/stability checks.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import runpy
import traceback

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner', required=True, choices=('vanna', 'haystack_rasa'))
    args = parser.parse_args()
    protocol = read(ROOT / 'EFFECTIVE_PROTOCOL.json')
    engine = runpy.run_path(str(ROOT / 'engine/replay.py'))
    native = runpy.run_path(str(ROOT / 'native.py'))['Dispatcher']()
    bank = engine['BankIndex'](read(ROOT / 'NATIVE_BANK.json'))
    ready = read(ROOT / 'READY_FREEZE.json')
    methods = protocol['fresh_confirmation']['methods']
    matrix = [(cid, method) for cid in bank.cases if ready['case_catalog'][cid]['owner'] == args.owner for method in methods]
    matrix.sort(key=lambda value: digest([20261201, 'fresh-method-order', args.owner, *value]))
    native.check_owner(args.owner, True)
    for case_id, method in matrix:
        folder = ROOT / 'fresh_confirmation' / case_id / method
        if (folder / 'TRAJECTORY.json').exists():
            continue
        if folder.exists():
            raise ValueError('Incomplete fresh cell is preserved; no implicit retry is permitted: ' + str(folder))
        folder.mkdir(parents=True)
        rows_path = folder / 'ACTUAL_OBSERVATIONS.jsonl'
        selected_rows = []

        def callback(cid, state, task, p, purpose, operation_id):
            row = native.run(cid, task, state, p, purpose=purpose,
                collection_phase='confirmation', operation_id='confirmation:' + operation_id)
            selected_rows.append(row)
            with rows_path.open('a', encoding='utf-8') as handle:
                handle.write(json.dumps({'operation_id': operation_id, 'purpose': purpose, 'record': row}, sort_keys=True) + '\n')
                handle.flush()
            return row

        n = len(bank.cases[case_id]['task_ids'])
        try:
            trajectory = engine['run_trajectory'](bank, protocol, case_id=case_id, method=method,
                native_pass=0, frame='requests', budget_level=0,
                impact_level='observed_native_edges', judgment_channel='exact',
                profile_reuse='exact_state', endpoint_reuse='none',
                mask_seed=protocol['replay']['mask_seeds'][0], ranking_seed=protocol['replay']['ranking_seeds'][0],
                episodes=4, budget_override=8 * n, native_callback=callback)
            if trajectory['live_callback_calls'] != len(selected_rows) or len(selected_rows) > 8 * n:
                raise ValueError('Fresh request callback accounting differs from the matched budget')
            stability = []
            for row in selected_rows:
                reference = bank.record(case_id, row['state'], row['task_id'], row['pass_index'])
                stability.append(row['contract_pass'] == reference['contract_pass'])
            with (folder / 'TRAJECTORY.json').open('x', encoding='utf-8') as handle:
                handle.write(json.dumps(trajectory, indent=2, sort_keys=True) + '\n')
            with (folder / 'STABILITY.json').open('x', encoding='utf-8') as handle:
                handle.write(json.dumps({'case_id': case_id, 'method': method,
                    'completed_at_utc': datetime.now(timezone.utc).isoformat(),
                    'actual_fresh_native_task_calls': len(selected_rows),
                    'all_selected_contract_outcomes_match_bank': all(stability),
                    'matching_observations': sum(stability), 'observation_count': len(stability),
                    'scope': 'Actual selected outputs; unselected opportunities are evaluated from the sealed bank only after the trajectory.'}, indent=2) + '\n')
            print(json.dumps({'case_id': case_id, 'method': method, 'actual_native_calls': len(selected_rows),
                'budget': 8 * n, 'bank_stability': all(stability), 'metrics': trajectory['metrics']['totals']}), flush=True)
        except Exception:
            (folder / 'RETAINED_INCIDENT.txt').write_text(traceback.format_exc(), encoding='utf-8')
            raise
    native.check_owner(args.owner, True)
    print(json.dumps({'owner': args.owner, 'status': 'COMPLETE_FRESH_POLICY_CONFIRMATION',
        'cells': len(matrix), 'fresh_model_or_paid_provider_calls': 0}), flush=True)


if __name__ == '__main__':
    main()
