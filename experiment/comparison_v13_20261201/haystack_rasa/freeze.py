"""Bind complete new source/environment/code/input closure before native outputs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import ast

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    target = ROOT / 'EXECUTION_FREEZE.json'
    if target.exists():
        raise FileExistsError('Preserve the original execution freeze')
    if (ROOT / 'NATIVE_ATTEMPT_LEDGER.jsonl').exists():
        raise ValueError('Native attempts exist before initial freeze')
    authority_files = ('PROTOCOL.json', 'meter.py', 'CASE_ACTIVATIONS.json')
    for name in authority_files:
        if not (ROOT.parent / name).is_file():
            raise FileNotFoundError('Root authority absent: ' + name)
    activation = json.loads((ROOT.parent / 'CASE_ACTIVATIONS.json').read_text(encoding='utf-8'))
    if activation['common_protocol_sha256'] != sha(ROOT.parent / 'PROTOCOL.json'):
        raise ValueError('Root activation does not bind the current common protocol')
    registered = {case['case_id']: case for case in activation['cases']}
    catalog = json.loads((ROOT / 'CATALOG.json').read_text(encoding='utf-8'))
    for case in catalog['cases']:
        expected = registered[case['case_id']]
        if (expected['owner'] != 'haystack_rasa'
                or expected['task_ids'] != [task['task_id'] for task in case['tasks']]
                or expected['changed_tokens'] != case['changed_tokens']
                or expected['source_pair']['fixed_commit'] != case['commits']['fixed']
                or expected['source_pair']['buggy_parent'] != case['commits']['buggy']):
            raise ValueError('Owner catalog differs from root activation')
    code = ['CATALOG.json', 'contracts.py', 'haystack_worker.py', 'rasa_worker.py',
            'dispatch.py', 'collect_bank.py', 'freeze.py']
    for name in code:
        if name.endswith('.py'):
            ast.parse((ROOT / name).read_text(encoding='utf-8'), filename=name)
    bindings = {name: sha(ROOT / name) for name in code}
    for folder in ('source', 'env_clean', 'rasa_deps', 'setup', 'provenance'):
        for path in sorted((ROOT / folder).rglob('*')):
            if path.is_file():
                bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    source_bindings = json.loads((ROOT / 'provenance/SOURCE_BINDINGS.json').read_text(encoding='utf-8'))
    for source in source_bindings['sources'].values():
        for name, expected in source['files'].items():
            if sha(ROOT / source['source_root'] / name) != expected:
                raise ValueError('Source copy changed before freeze: ' + name)
    value = {'schema_version': 'v13-owner-complete-execution-freeze-1',
             'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'native_attempts_before_freeze': 0,
             'root_authority_sha256': {name: sha(ROOT.parent / name) for name in authority_files},
             'dispatch_code_input_sha256': {name: bindings[name] for name in code},
             'bound_file_sha256': dict(sorted(bindings.items())),
             'source_scope': 'Complete unchanged upstream production package files, not reconstructed target functions. Full source archive provenance remains in the protected qualification artifacts.',
             'case_task_counts': {case['case_id']: len(case['tasks']) for case in json.loads((ROOT / 'CATALOG.json').read_text(encoding='utf-8'))['cases']},
             'native_bank_plan': 138, 'max_target_attempts_per_case_bank_plus_confirmation': 300,
             'root_ready_gate': 'Unified root meter refuses all reservations until READY_FREEZE binds final protocol, root engine and this execution freeze.'}
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'OWNER_FROZEN_BEFORE_NATIVE_TARGETS',
                      'freeze_sha256': sha(target), 'bindings': len(bindings)}))


if __name__ == '__main__':
    main()
