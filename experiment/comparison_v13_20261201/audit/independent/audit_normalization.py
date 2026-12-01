"""Saved bank normalization and state-context checks; no application imports."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import json
import hashlib

ROOT = Path(__file__).resolve().parents[3] / 'experiment/comparison_v13_20261201'


def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def audit():
    bank = read(ROOT / 'NATIVE_BANK.json')
    rows = [json.loads(line) for owner in ('vanna', 'haystack_rasa')
            for line in (ROOT / ('BANK_RECORDS_' + owner + '.jsonl')).read_text(encoding='utf-8').splitlines()]
    assert rows == bank['records'] and len(rows) == 264
    assert bank['cases'][:3] == read(ROOT / 'vanna/CASE_EXPORT.json')['cases']
    frozen = read(ROOT / 'haystack_rasa/EXECUTION_FREEZE.json')['bound_file_sha256']
    computed = []
    for definition in read(ROOT / 'haystack_rasa/CATALOG.json')['cases']:
        case = next(c for c in bank['cases'] if c['case_id'] == definition['case_id'])
        assert case['task_ids'] == [t['task_id'] for t in definition['tasks']]
        runtime = ('CPython3.12.10-Windows-pinned-package-closure' if definition['codebase'] == 'haystack'
                   else 'rasa/rasa@sha256:a48a3523e70997282c4ab8fd86bd4702f29178a840bcfd6b673b21704f731652')
        envprefix = 'env_clean/' if definition['codebase'] == 'haystack' else 'rasa_deps/'
        env = {key: value for key, value in frozen.items() if key.startswith(envprefix)}
        shared = {key: value for key, value in definition.items()
                  if key not in ('tasks', 'source_roots', 'commits', 'changed_tokens', 'case_id', 'codebase')
                  and not key.startswith(('reference_', 'expected_'))}
        configured = [{key: value for key, value in task.items() if key != 'reference_role'} for task in definition['tasks']]
        for state in ('fixed', 'buggy'):
            prefix = definition['source_roots'][state] + '/'
            closure = {key[len(prefix):]: value for key, value in frozen.items() if key.startswith(prefix)}
            expected = digest({'case_id': definition['case_id'], 'commit': definition['commits'][state],
                               'production_source': closure, 'configured_inputs': configured,
                               'case_common_configuration': shared, 'environment': env, 'runtime_identity': runtime})
            assert case['states'][state]['state_digest'] == expected
            computed.append((definition['case_id'], state))
    assert len({(r['case_id'], r['state'], r['task_id'], r['pass_index']) for r in rows}) == 264
    receipt_kinds = Counter()
    for row in rows:
        assert row['raw_sha256'] == sha(ROOT / row['raw_relative_path'])
        if row.get('receipt_digest_kind') == 'canonical_root_settlement_event':
            assert row['receipt_sha256'] == row['root_settlement_sha256']
            receipt_kinds['canonical_root_settlement_event'] += 1
        else:
            assert row['receipt_sha256'] == sha(ROOT / row['receipt_relative_path'])
            receipt_kinds['dispatcher_receipt_file_bytes'] += 1
    return {'status': 'PASS_SAVED_BANK_NORMALIZATION_AND_STATE_CONTEXT_RECONSTRUCTION',
            'checked_at_utc': datetime.now(timezone.utc).isoformat(),
            'normalized_rows_value_equal_canonical_root_records': 264, 'vanna_public_case_exports_value_equal': 3,
            'HR_state_context_digests_recomputed': len(computed), 'all_unique_case_task_state_pass_cells': 264,
            'raw_receipts_rehashed': 264, 'receipt_binding_kinds': dict(receipt_kinds),
            'source_sha256': {'bank': sha(ROOT / 'NATIVE_BANK.json'), 'root_ready': sha(ROOT / 'READY_FREEZE.json'),
                              'independent_auditor': sha(Path(__file__))},
            'new_application_imports_or_native_or_model_calls': 0,
            'scope': 'Normalization provenance and declared source/input/config/environment fixture identities only; no claim that ephemeral stores, timestamps or process identifiers are bitwise identical.'}


if __name__ == '__main__':
    result = audit()
    with Path(__file__).with_name('NORMALIZATION_AUDIT.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, sort_keys=True, indent=2); handle.write('\n')
    print(json.dumps(result, indent=2))
