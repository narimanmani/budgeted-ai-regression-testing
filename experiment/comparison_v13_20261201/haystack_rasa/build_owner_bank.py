"""Normalize preserved completed banks without new native application execution."""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def build(root=ROOT):
    root = Path(root).resolve()
    catalog = read(root / 'CATALOG.json')
    frozen = read(root / 'EXECUTION_FREEZE.json')
    cases = []
    records = []
    for definition in catalog['cases']:
        environment_prefix = 'env_clean/' if definition['codebase'] == 'haystack' else 'rasa_deps/'
        environment = {name: value for name, value in frozen['bound_file_sha256'].items()
                       if name.startswith(environment_prefix)}
        runtime_identity = ('CPython3.12.10-Windows-pinned-package-closure' if definition['codebase'] == 'haystack'
                            else 'rasa/rasa@sha256:a48a3523e70997282c4ab8fd86bd4702f29178a840bcfd6b673b21704f731652')
        completed_owner_case = root / ('BANK_ROWS_' + definition['case_id'] + '.json')
        if completed_owner_case.is_file():
            rows = read(completed_owner_case)['rows']
        else:
            canonical = root.parent / 'BANK_RECORDS_haystack_rasa.jsonl'
            rows = [json.loads(line) for line in canonical.read_text(encoding='utf-8').splitlines()
                    if json.loads(line)['case_id'] == definition['case_id']]
        n = len(definition['tasks'])
        wanted = {(task['task_id'], state, p) for task in definition['tasks']
                  for state in ('fixed', 'buggy') for p in (0, 1, 2)}
        observed = {(row['task_id'], row['state'], row['pass_index']) for row in rows}
        if len(rows) != 6 * n or observed != wanted:
            raise ValueError('Variable-size native bank is incomplete')
        public_inputs = [{key: value for key, value in task.items() if key != 'reference_role'}
                         for task in definition['tasks']]
        common_configuration = {key: value for key, value in definition.items()
                                if key not in ('tasks', 'source_roots', 'commits', 'changed_tokens', 'case_id', 'codebase')
                                and not key.startswith(('reference_', 'expected_'))}
        states = {}
        for state in ('fixed', 'buggy'):
            prefix = definition['source_roots'][state] + '/'
            source = {key[len(prefix):]: value for key, value in frozen['bound_file_sha256'].items() if key.startswith(prefix)}
            states[state] = {'state_digest': digest({'case_id': definition['case_id'],
                                                    'commit': definition['commits'][state],
                                                    'production_source': source,
                                                    'configured_inputs': public_inputs,
                                                    'case_common_configuration': common_configuration,
                                                    'environment': environment,
                                                    'runtime_identity': runtime_identity}),
                             'changed_tokens': definition['changed_tokens']}
        cases.append({'case_id': definition['case_id'], 'codebase': definition['codebase'],
                      'task_ids': [task['task_id'] for task in definition['tasks']],
                      'states': states, 'changed_tokens': definition['changed_tokens'],
                      'common_setup_seconds': 0.0,
                      'cost_scope': 'Native constructors/setup and import/bootstrap are retained per record; no additional shared setup allocation. Source/env copying and full integrity hashing are research overhead.'})
        records.extend(rows)
    return {'schema_version': 'v13-independent-case-bank-1', 'cases': cases, 'records': records,
            'scope': 'Three source-informed native framework/subsystem cases. Private reference outcomes are evaluator-owned and must not be passed to chooser/profile views.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve prior normalized bank')
    value = build()
    args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'cases': len(value['cases']), 'native_records': len(value['records'])}))
