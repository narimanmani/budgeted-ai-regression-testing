"""Verify saved Vanna comparison receipts using only the standard library.

This neither imports Vanna nor executes native tasks. Missing distributed
runtime bytes are explicitly skipped unless require_environment is requested.
"""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import math
import runpy


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(owner_root, require_environment=False, require_complete_bank=True):
    root = Path(owner_root).resolve()
    phase = root.parent
    spec = read(root / 'SUITES.json')
    frozen = read(root / 'EXECUTION_FREEZE.json')
    for name, digest in frozen['root_authority_sha256'].items():
        require(sha(phase / name) == digest, 'Root authority changed: ' + name)
    for name, digest in frozen['bound_files'].items():
        require(sha(root / name) == digest, 'Frozen Vanna execution binding changed: ' + name)
    supplement = read(root / 'AUTHORITY_SUPPLEMENT.json')
    require(supplement['original_execution_freeze_sha256'] == sha(root / 'EXECUTION_FREEZE.json'), 'Authority supplement lost original freeze')
    for name, digest in supplement['root_authority_sha256'].items():
        require(sha(phase / name) == digest, 'Supplement authority changed: ' + name)
    assets = read(root / 'FINAL_ASSET_MANIFEST.json')
    checked = skipped = 0
    for name, digest in assets['files'].items():
        require('..' not in Path(name).parts and not Path(name).is_absolute(), 'Unsafe asset identity')
        if name.startswith(('runtime_memory/', 'runtime_flask/')) and not require_environment:
            skipped += 1
            continue
        require(sha(root / name) == digest, 'Runtime/source asset changed: ' + name)
        checked += 1
    meter = runpy.run_path(str(phase / 'meter.py'))
    ledger = meter['rows']()
    case_by_id = {case['case_id']: (label, case) for label, case in spec['cases'].items()}
    reservations = {row['dispatch_id']: row for row in ledger if row['event'] == 'RESERVED' and row['case_id'] in case_by_id}
    settlements = [row for row in ledger if row['event'] == 'SETTLED' and row['case_id'] in case_by_id]
    require(len({row['dispatch_id'] for row in settlements}) == len(settlements), 'Duplicate root settlements')
    evaluate = runpy.run_path(str(root / 'contracts.py'))['evaluate']
    seen_bank = set()
    cases = {}
    checks_count = 0
    blocked = Counter()
    physical = Counter()
    for settled in settlements:
        reserved = reservations[settled['dispatch_id']]
        require(reserved['event_sha256'] == settled['reservation_event_sha256'], 'Dispatch/settlement link changed')
        if settled['return_code'] != 0 or settled['timed_out'] or settled['receipt_relative_path'] is None:
            physical['retained_environment_or_timeout_attempts'] += 1
            continue
        path = phase / settled['receipt_relative_path']
        require(sha(path) == settled['receipt_sha256'], 'Raw receipt changed')
        raw = read(path)
        label, case = case_by_id[raw['case_id']]
        task = next(row for row in case['tasks'] if row['task_id'] == raw['task_id'])
        require(raw['dispatch_id'] == reserved['dispatch_id'], 'Worker root reservation mismatch')
        require(raw['root_reservation_event_sha256'] == reserved['event_sha256'], 'Worker reservation commitment mismatch')
        require((raw['task_id'], raw['state'], raw['pass_index'], raw['collection_phase']) == (reserved['task_id'], reserved['state'], reserved['pass_index'], reserved['collection_phase']), 'Wrong worker input')
        require(raw['unhandled_exception'] is None and raw['environment_integrity_pass'], 'Native environmental failure')
        require(raw['source_commit'] == case['commits'][raw['state']], 'Incorrect exact source state')
        require(raw['suites_sha256'] == sha(root / 'SUITES.json'), 'Worker input binding changed')
        require(raw['execution_freeze_sha256'] == sha(root / 'EXECUTION_FREEZE.json'), 'Worker freeze binding changed')
        require(raw['paid_provider_or_LLM_or_old_service_calls'] == raw['learned_model_assets'] == 0, 'Forbidden provider/model operation')
        for step in raw['stdlib_bootstrap_events']:
            require(step['verified_same_stdlib_listener'], 'Unverified bootstrap IPC')
        blocked.update(raw['guard_attempts'])
        for event in raw['guard_details']:
            probes = [frame for frame in event['stack'] if frame['function'] == '_has_ipv6' and frame['file'].replace('\\', '/').endswith('/urllib3/util/connection.py')]
            require(event['event'] == 'socket.bind' and probes, 'Unexpected blocked dispatch')
            for probe in probes:
                original = probe['file'].replace('\\', '/')
                runtime = case['environment']
                marker = '/' + runtime + '/'
                require(marker in original, 'Guard probe did not execute the active source-only runtime')
                relative_probe = runtime + '/' + original.split(marker, 1)[1]
                require(relative_probe in assets['files'], 'Guard probe dependency was not frozen')
        checks = evaluate(spec, label, task, raw)
        require(checks == raw['checks'], 'Saved checks differ from frozen input/raw output reconstruction')
        passed = bool(checks) and all(checks.values())
        require(passed == raw['contract_pass'], 'Saved contract flag differs')
        expected = raw['state'] == 'fixed' or task['expected_buggy_pass']
        require(passed == expected, 'Unexpected product contract outcome retained; cannot admit silently')
        if not passed:
            require(raw['source_linked_failure'], 'Not a source-linked expected regression')
        for name, info in raw['loaded_vanna_sources'].items():
            require(info['path'].startswith('sources/' + label + '/' + raw['state'] + '/src/vanna/'), 'Wrong production module origin')
            require(assets['files'][info['path']] == info['sha256'], 'Loaded module differs from fixed closure')
        if label == 'memory':
            require(raw['persistent_sqlite']['exists'], 'Real persistent native database missing')
            require(raw['native_backend']['client_class'].startswith('chromadb.') and raw['native_backend']['collection_class'].startswith('chromadb.'), 'Not the declared actual Chroma backend')
            backend_calls = [row for row in raw['production_call_trace'] if '/site-packages/chromadb/' in row['path'] and row['stage'] == 'entry']
            require(any(row['function'].endswith('upsert') for row in backend_calls), 'Native collection write path missing')
            require(any(row['function'].endswith(('get', 'query', 'delete')) for row in backend_calls), 'Native collection read/query/delete path missing')
        else:
            require(any('/src/vanna/flask/' in row['path'] and row['stage'] == 'entry' for row in raw['production_call_trace']), 'Public native Flask route path missing')
            require(any('/site-packages/flask/' in row['path'] and row['stage'] == 'entry' for row in raw['production_call_trace']), 'Actual Flask dispatch path missing')
            if task['action'] == 'chart' and task.get('df_present', True) and passed:
                require(any(row['function'].endswith('get_plotly_figure') and '/src/vanna/' in row['path'] for row in raw['production_call_trace']), 'Inherited native plotting code missing')
                require(any(row['function'].endswith('to_json') and '/site-packages/plotly/' in row['path'] for row in raw['production_call_trace']), 'Actual Plotly serialization missing')
        for name, digest in raw['executed_file_sha256'].items():
            require(assets['files'][name] == digest, 'Executed production/dependency file differs')
        actual = set()
        prefix = 'sources/' + label + '/' + raw['state'] + '/'
        for row in raw['production_call_trace']:
            if row['stage'] in ('setup', 'entry', 'cleanup') and row['path'].startswith(prefix):
                actual.add('code:' + row['path'][len(prefix):] + '/' + row['function'])
        if label != 'memory':
            actual.add('code:route' + raw['request']['path'])
        require(sorted(actual) == raw['observed_dependency_tokens'], 'Dependency footprint is not the actual trace/route projection')
        for field in ('elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds', 'startup_seconds', 'feature_seconds', 'checker_seconds'):
            require(type(raw[field]) in (float, int) and math.isfinite(raw[field]) and raw[field] >= 0, 'Invalid measured cost')
        counts = cases.setdefault(raw['case_id'], Counter())
        counts[raw['collection_phase'] + '_valid_native_calls'] += 1
        counts['public_memory_API_operations'] += len(raw['api_operations'])
        counts['in_process_HTTP_requests'] += label != 'memory'
        counts['recorded_external_code_replies'] += len(raw['external_provider_replies'])
        checks_count += len(checks)
        if raw['collection_phase'] == 'bank':
            key = (raw['case_id'], raw['task_id'], raw['state'], raw['pass_index'])
            require(key not in seen_bank, 'Duplicate admitted bank cell')
            seen_bank.add(key)
            if task['expected_buggy_pass']:
                counts['bank_unaffected_contract_passes'] += 1
            elif raw['state'] == 'fixed':
                counts['bank_fixed_revealing_passes'] += 1
            else:
                counts['bank_buggy_revealing_failures'] += 1
        physical['valid_native_calls'] += 1
    wanted = {(case['case_id'], task['task_id'], state, index) for case in spec['cases'].values() for task in case['tasks'] for state in ('fixed', 'buggy') for index in (0, 1, 2)}
    if require_complete_bank:
        require(seen_bank == wanted, 'The complete predeclared native bank is missing')
    return {'status': 'PASS_SAVED_VANNA_COMPARISON_EVIDENCE', 'cases': {key: dict(value) for key, value in cases.items()},
            'bank_cells_verified': len(seen_bank), 'bank_cells_planned': len(wanted), 'functional_checks_reconstructed': checks_count,
            'physical_native_reservations': len(reservations), 'physical_settlements': len(settlements), 'physical': dict(physical),
            'blocked_guard_events': dict(blocked), 'asset_files_verified': checked, 'installed_runtime_files_skipped': skipped,
            'installed_runtime_bytes_verified': require_environment, 'native_or_model_calls_in_this_verification': 0,
            'scope': 'Saved bytes, root meter, frozen references and trace projection; not a fresh native run, whole-application deployment or proof of semantic checker accuracy.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--require-runtime', action='store_true')
    parser.add_argument('--allow-incomplete-bank', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists(): raise FileExistsError('Use a fresh saved-check output')
    result = verify(args.root, args.require_runtime, not args.allow_incomplete_bank)
    text = json.dumps(result, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding='utf-8')
    print(text, end='')
