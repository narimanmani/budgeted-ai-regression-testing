"""Collect the three declared case banks through the unified root native meter."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import runpy

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--case-id', help='Collect one registered case; otherwise all owner cases')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'CATALOG.json').read_text(encoding='utf-8'))
    dispatch = runpy.run_path(str(ROOT / 'dispatch.py'))
    meter = runpy.run_path(str(ROOT.parent / 'meter.py'))
    cases = [case for case in catalog['cases'] if args.case_id in (None, case['case_id'])]
    if not cases:
        raise ValueError('Unknown owner case')
    for case in cases:
        output = ROOT / ('BANK_ROWS_' + case['case_id'] + '.json')
        if output.exists():
            raise FileExistsError('Preserve completed bank, do not overwrite')
        dispatch['check_bindings'](True)
        rows = []
        for pass_index in (0, 1, 2):
            for task in case['tasks']:
                for state in ('fixed', 'buggy'):
                    label = 'bank:' + case['case_id'] + ':' + task['task_id'] + ':' + state + ':p' + str(pass_index)
                    reservation = meter['reserve'](case['case_id'], task['task_id'], state, pass_index,
                                                    purpose='bank', collection_phase='bank',
                                                    operation_id=label, owner='haystack_rasa')
                    try:
                        row = dispatch['dispatch_task'](case_id=case['case_id'], task_id=task['task_id'], state=state,
                                                        pass_index=pass_index, label=label, frame='bank',
                                                        root_reservation_path=reservation['reservation_path'])
                    except Exception as exc:
                        meter['settle'](reservation, return_code=-999,
                                        extra={'classification': 'RETAINED_COLLECTION_INCIDENT', 'exception': repr(exc)})
                        raise
                    meter['settle'](reservation, row['receipt_path'],
                                    extra={'raw_sha256': row['raw_sha256'], 'contract_pass': row['contract_pass']})
                    rows.append(row)
                    expected = not (task['reference_role'] == 'affected' and state == 'buggy')
                    print(json.dumps({'case_id': case['case_id'], 'task_id': task['task_id'], 'state': state,
                                      'pass_index': pass_index, 'contract_pass': row['contract_pass'],
                                      'dispatch_id': reservation['dispatch_id']}), flush=True)
                    if row['contract_pass'] != expected:
                        raise RuntimeError('Observed task contract differs from the source-informed hypothesis; preserve and review before further collection')
        dispatch['check_bindings'](True)
        with output.open('x', encoding='utf-8') as handle:
            handle.write(json.dumps({'case_id': case['case_id'], 'completed_at_utc': datetime.now(timezone.utc).isoformat(),
                                     'rows': rows, 'bank_observations': len(rows)}, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
