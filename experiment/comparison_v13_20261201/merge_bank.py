"""Normalize the six newly collected case banks without native execution."""
from pathlib import Path
import argparse
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def public_hr_cases():
    base = ROOT / 'haystack_rasa'
    catalog = read(base / 'CATALOG.json')
    frozen = read(base / 'EXECUTION_FREEZE.json')['bound_file_sha256']
    output = []
    for definition in catalog['cases']:
        env_prefix = 'env_clean/' if definition['codebase'] == 'haystack' else 'rasa_deps/'
        env = {name: sha for name, sha in frozen.items() if name.startswith(env_prefix)}
        identity = ('CPython3.12.10-Windows-pinned-package-closure' if definition['codebase'] == 'haystack'
            else 'rasa/rasa@sha256:a48a3523e70997282c4ab8fd86bd4702f29178a840bcfd6b673b21704f731652')
        inputs = [{key: value for key, value in task.items() if key != 'reference_role'} for task in definition['tasks']]
        common = {key: value for key, value in definition.items()
                  if key not in ('tasks', 'source_roots', 'commits', 'changed_tokens', 'case_id', 'codebase')
                  and not key.startswith(('reference_', 'expected_'))}
        states = {}
        for state in ('fixed', 'buggy'):
            prefix = definition['source_roots'][state] + '/'
            source = {key[len(prefix):]: sha for key, sha in frozen.items() if key.startswith(prefix)}
            states[state] = {'state_digest': digest({'case_id': definition['case_id'],
                'commit': definition['commits'][state], 'production_source': source,
                'configured_inputs': inputs, 'case_common_configuration': common,
                'environment': env, 'runtime_identity': identity}),
                'commit': definition['commits'][state], 'changed_tokens': definition['changed_tokens']}
        output.append({'case_id': definition['case_id'], 'codebase': definition['codebase'],
            'task_ids': [task['task_id'] for task in definition['tasks']], 'states': states,
            'changed_tokens': definition['changed_tokens'], 'common_setup_seconds': 0.0,
            'state_identity_scope': 'Logical fixed source/input/config/runtime fixture identity; not a bitwise fresh database, process, UUID or timestamp identity.',
            'owner': 'haystack_rasa'})
    return output


def build():
    cases = read(ROOT / 'vanna/CASE_EXPORT.json')['cases'] + public_hr_cases()
    rows = []
    for owner in ('vanna', 'haystack_rasa'):
        path = ROOT / ('BANK_RECORDS_' + owner + '.jsonl')
        rows.extend(json.loads(line) for line in path.read_text(encoding='utf-8').splitlines())
    bank = {'schema_version': 'v13-independent-case-bank-1', 'cases': cases, 'records': rows,
        'scope': 'Six source-informed known-fault mixed native suites; original four-case study is a separately preserved reference frame, not pooled here.',
        'native_physical_records': len(rows), 'new_native_executions_by_normalization': 0}
    engine = runpy.run_path(str(ROOT / 'engine/replay.py'))
    engine['BankIndex'](bank)
    if len(cases) != 6 or len(rows) != 264:
        raise ValueError('The frozen six-case/264-record bank is incomplete')
    for row in rows:
        path = ROOT / row['raw_relative_path']
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['raw_sha256']:
            raise ValueError('Native source receipt changed')
    return bank


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'NATIVE_BANK.json')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve the previous normalized bank')
    value = build()
    args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'cases': len(value['cases']), 'native_records': len(value['records']), 'status': 'PASS_NORMALIZED_BANK'}))
