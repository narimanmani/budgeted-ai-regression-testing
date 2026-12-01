"""Read-only native owner evidence verification, no application imports/execution."""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import math
import runpy


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def safe(root, value):
    path = Path(value)
    if path.is_absolute() or '..' in path.parts or ':' in value or '\\' in value:
        raise ValueError('Noncanonical evidence path')
    result = root / path
    if not result.resolve().is_relative_to(root.resolve()):
        raise ValueError('Evidence path escapes owner')
    return result


def verify(owner_root, require_environment=False, require_bank_complete=True):
    root = Path(owner_root).resolve()
    phase = root.parent
    frozen = read(root / 'EXECUTION_FREEZE.json')
    catalog = read(root / 'CATALOG.json')
    cases = {case['case_id']: case for case in catalog['cases']}
    checks = runpy.run_path(str(root / 'contracts.py'))
    verified, skipped = 0, 0
    for name, digest in frozen['root_authority_sha256'].items():
        if sha(safe(phase, name)) != digest:
            raise ValueError('Root execution authority changed: ' + name)
    for name, digest in frozen['bound_file_sha256'].items():
        if name.startswith('env_clean/') and not require_environment:
            skipped += 1
            continue
        if sha(safe(root, name)) != digest:
            raise ValueError('Frozen source/environment/code/input changed: ' + name)
        verified += 1
    meter = runpy.run_path(str(phase / 'meter.py'))
    meter['authority']()
    global_rows = meter['rows']()
    global_reserved = {row['dispatch_id']: row for row in global_rows if row['event'] == 'RESERVED'}
    global_settled = {row['dispatch_id']: row for row in global_rows if row['event'] == 'SETTLED'}
    ledger_path = root / 'NATIVE_ATTEMPT_LEDGER.jsonl'
    ledger = [json.loads(line) for line in ledger_path.read_text(encoding='utf-8').splitlines()]
    reserved = [row for row in ledger if row['event'] == 'RESERVED']
    settled = [row for row in ledger if row['event'] == 'SETTLED']
    if len(reserved) != len(settled) or len({row['label'] for row in reserved}) != len(reserved):
        raise ValueError('Incomplete or duplicate owner reservation chain')
    settled_by_label = {row['label']: row for row in settled}
    totals = Counter()
    outcomes = {}
    bank_keys = set()
    worker_pids = set()
    raw_paths = []
    for reservation in reserved:
        settlement = settled_by_label[reservation['label']]
        case = cases[reservation['case_id']]
        task = next(task for task in case['tasks'] if task['task_id'] == reservation['task_id'])
        # Portably map the old host reservation filename through the phase namespace.
        parent_file = Path(reservation['root_reservation_path'].replace('\\', '/')).name
        parent = read(phase / 'METER/reservations' / parent_file)
        if sha(phase / 'METER/reservations' / parent_file) != reservation['root_reservation_sha256']:
            raise ValueError('Root reservation bytes changed')
        global_res = global_reserved[parent['dispatch_id']]
        global_done = global_settled[parent['dispatch_id']]
        if global_res['event_sha256'] != parent['event_sha256'] or global_done['reservation_event_sha256'] != parent['event_sha256']:
            raise ValueError('Owner and root meter linkage differs')
        if (reservation['case_id'], reservation['task_id'], reservation['state'], reservation['pass_index']) != (parent['case_id'], parent['task_id'], parent['state'], parent['pass_index']):
            raise ValueError('Root/native invocation identity differs')
        path = safe(root, settlement['raw_relative_path'])
        if sha(path) != settlement['raw_sha256']:
            raise ValueError('Raw result changed')
        raw_paths.append(path)
        raw = read(path)
        receipt = path.parent / 'DISPATCH_RECEIPT.json'
        if sha(receipt) != global_done['receipt_sha256']:
            raise ValueError('Root settled receipt binding differs')
        for name in ('stdout', 'stderr'):
            if sha(path.parent / (name + '.txt')) != settlement[name + '_sha256']:
                raise ValueError('Worker stdout/stderr changed')
        if settlement['return_code'] or settlement['timed_out'] or raw['unhandled_exception'] or raw['guard_attempts']:
            raise ValueError('Unresolved native dispatch/setup/guard incident: ' + str(path))
        if raw['llm_provider_calls'] or raw['learned_model_assets']:
            raise ValueError('Forbidden model/provider operation')
        for key in ('case_id', 'task_id', 'state', 'pass_index', 'frame'):
            if raw[key] != reservation[key]:
                raise ValueError('Worker identity mismatch')
        if raw['source_commit'] != case['commits'][raw['state']] or raw['catalog_sha256'] != sha(root / 'CATALOG.json') or raw['freeze_sha256'] != sha(root / 'EXECUTION_FREEZE.json'):
            raise ValueError('Worker source/input/freeze provenance differs')
        expected_checks = (checks['haystack_checks'] if case['codebase'] == 'haystack' else checks['rasa_checks'])(task, raw)
        passed = bool(expected_checks) and all(expected_checks.values())
        if expected_checks != raw['checks'] or passed != raw['contract_pass'] or passed != settlement['contract_pass']:
            raise ValueError('Frozen-input/raw-output reference reconstruction differs')
        expected_pass = not (task['reference_role'] == 'affected' and raw['state'] == 'buggy')
        if passed != expected_pass:
            raise ValueError('Source-informed mixed-suite hypothesis did not hold')
        if not expected_pass:
            if case['case_id'] == 'HAYSTACK_JOINED_DEFAULT':
                exc = raw['target_exception'] or {}
                if (exc.get('type') != 'PipelineRuntimeError'
                        or "'NoneType' object has no attribute 'meta'" not in exc.get('message', '')
                        or 'answer_builder.py' not in exc.get('traceback', '')):
                    raise ValueError('Joined-default contract violation is not the source-linked defect')
            elif case['case_id'] == 'HAYSTACK_AGENT_OPTIONAL_PROMPT':
                if raw['target_exception'] is not None or [key for key, ok in expected_checks.items() if not ok] != ['prompt_matches_frozen_inputs']:
                    raise ValueError('Agent contract violation is not the omitted-input defect')
            else:
                if raw['target_exception'] is not None or expected_checks['native_event_count'] is not True or expected_checks['native_event_sequence'] is not False:
                    raise ValueError('Tracker contract violation is not the source-linked order defect')
        actual_tokens = sorted({'code:' + entry['path'] + '/' + entry['function'] for entry in raw['production_call_trace']})
        if actual_tokens != raw['observed_dependency_tokens']:
            raise ValueError('Observed footprint differs from native trace')
        for name, digest in raw['executed_source_sha256'].items():
            key = case['source_roots'][raw['state']] + '/' + name
            if digest != frozen['bound_file_sha256'][key] or sha(safe(root, key)) != digest:
                raise ValueError('Executed production source differs')
        if case['codebase'] == 'rasa' and task['backend'] == 'sql':
            if sha(safe(root, raw['database_relative_path'])) != raw['database_sha256']:
                raise ValueError('Native SQLite evidence changed')
            if 'INDEXED BY' in raw['production_query']:
                raise ValueError('Upstream query was forced')
            order = 'ORDER BY events.timestamp' if raw['state'] == 'buggy' else 'ORDER BY events.id'
            if order not in raw['production_query']:
                raise ValueError('Actual native SQL order does not match the source variant')
        for name in ('elapsed_seconds', 'native_setup_seconds', 'startup_seconds', 'feature_seconds', 'checker_seconds'):
            value = raw[name]
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError('Invalid exclusive native cost component')
        if raw['elapsed_seconds'] + raw['native_setup_seconds'] <= 0:
            raise ValueError('Native work was not timed')
        worker_pids.add((case['codebase'], raw['bootstrap']['pid'], reservation['label']))
        totals['native_attempts'] += 1
        totals['functional_checks_reconstructed'] += len(expected_checks)
        totals['model_calls'] += raw['llm_provider_calls']
        totals['external_fixture_operations'] += raw['external_fixture_operations']
        frame_counts = outcomes.setdefault(case['case_id'], {}).setdefault(raw['frame'], Counter())
        frame_counts['valid_observations'] += 1
        frame_counts['contract_passes' if passed else 'contract_violations'] += 1
        if task['reference_role'] == 'affected':
            frame_counts['affected_observations'] += 1
        else:
            frame_counts['unaffected_control_passes'] += int(passed)
        if raw['frame'] == 'bank':
            key = (raw['case_id'], raw['task_id'], raw['state'], raw['pass_index'])
            if key in bank_keys:
                raise ValueError('Duplicate bank cell')
            bank_keys.add(key)
    expected_bank = {(case['case_id'], task['task_id'], state, p) for case in catalog['cases']
                     for task in case['tasks'] for state in ('fixed', 'buggy') for p in (0, 1, 2)}
    if require_bank_complete and bank_keys != expected_bank:
        raise ValueError('The variable-size three-case bank is incomplete')
    if any(sum(row['case_id'] == case_id for row in reserved) > 300 for case_id in cases):
        raise ValueError('Owner case attempt cap exceeded')
    return {'status': 'PASS_SAVED_HAYSTACK_RASA_COMPARISON_EVIDENCE',
            'frozen_bindings_checked': verified, 'installed_environment_files_skipped': skipped,
            'installed_environment_bytes_checked': require_environment,
            'native_bank_observations': len(bank_keys), 'expected_bank_observations': len(expected_bank),
            'all_native_attempts_including_confirmation': len(reserved),
            'fresh_worker_receipts': len(worker_pids),
            'counts': dict(totals),
            'cases': {case_id: {frame: dict(counts) for frame, counts in frames.items()} for case_id, frames in outcomes.items()},
            'new_application_imports_or_native_executions': 0,
            'scope': 'Saved-byte, native-path and frozen-input contract consistency; not a new native run, independent application validation or scientific validity proof.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--require-environment', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Choose a fresh verification destination')
    text = json.dumps(verify(args.root, args.require_environment), indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding='utf-8')
    print(text, end='')
