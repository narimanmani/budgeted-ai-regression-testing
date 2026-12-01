"""Bounded single-task native dispatch, linked to a root pre-dispatch reservation."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import subprocess
import time
import runpy

ROOT = Path(__file__).resolve().parent
IMAGE = 'rasa/rasa@sha256:a48a3523e70997282c4ab8fd86bd4702f29178a840bcfd6b673b21704f731652'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def append(path, value):
    with path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(value, sort_keys=True) + '\n')


def check_bindings(full=False):
    frozen = read(ROOT / 'EXECUTION_FREEZE.json')
    for name, digest in frozen['root_authority_sha256'].items():
        if sha(ROOT.parent / name) != digest:
            raise ValueError('Root authority changed: ' + name)
    bindings = frozen['bound_file_sha256'] if full else frozen['dispatch_code_input_sha256']
    for name, digest in bindings.items():
        if sha(ROOT / name) != digest:
            raise ValueError('Frozen binding changed: ' + name)
    return frozen


def dispatch_task(*, case_id, task_id, state, pass_index, label, frame,
                  root_reservation_path):
    if state not in ('fixed', 'buggy') or frame not in ('bank', 'live'):
        raise ValueError('Unregistered frame/state')
    if frame == 'bank' and pass_index not in (0, 1, 2):
        raise ValueError('Bank passes must be 0/1/2')
    frozen = check_bindings(False)
    catalog = read(ROOT / 'CATALOG.json')
    case = next(c for c in catalog['cases'] if c['case_id'] == case_id)
    if task_id not in {task['task_id'] for task in case['tasks']}:
        raise ValueError('Task is not in the frozen catalog')
    root_reservation_path = Path(root_reservation_path).resolve()
    meter = runpy.run_path(str(ROOT.parent / 'meter.py'))
    parent = meter['validate_reservation'](root_reservation_path, case_id=case_id,
                                          task_id=task_id, state=state, pass_index=pass_index)
    expected_phase = 'bank' if frame == 'bank' else 'confirmation'
    if parent['collection_phase'] != expected_phase or parent['owner'] != 'haystack_rasa':
        raise ValueError('Root reservation role/owner differs')
    for key, value in [('case_id', case_id), ('task_id', task_id), ('state', state), ('frame', frame)]:
        if key in parent and parent[key] != value:
            raise ValueError('Root reservation differs from dispatch identity: ' + key)
    ledger = ROOT / 'NATIVE_ATTEMPT_LEDGER.jsonl'
    old = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines()] if ledger.exists() else []
    reserved = [row for row in old if row['event'] == 'RESERVED']
    if any(row['label'] == label for row in reserved):
        raise ValueError('Request label was already reserved')
    spent = sum(row['case_id'] == case_id for row in reserved)
    if spent >= 300:
        raise ValueError('Case 300-attempt cap reached')
    directory = ROOT / 'work' / frame / case_id / hashlib.sha256(label.encode('utf-8')).hexdigest()[:32]
    directory.mkdir(parents=True, exist_ok=False)
    output = directory / 'result.json'
    relative_output = output.relative_to(ROOT).as_posix()
    if case['codebase'] == 'haystack':
        argv = [str(ROOT / 'env_clean/Scripts/python.exe'), '-I', '-B', str(ROOT / 'haystack_worker.py'),
                '--case', case_id, '--task', task_id, '--state', state,
                '--pass-index', str(pass_index), '--frame', frame,
                '--request-label', label, '--output', str(output)]
        container_name = None
    else:
        container_name = 'tosem-v13-rasa-' + hashlib.sha256(label.encode('utf-8')).hexdigest()[:24]
        argv = ['docker', 'run', '--rm', '--name', container_name, '--network', 'none',
                '--read-only', '--cpus', '2', '--memory', '4g',
                '--tmpfs', '/tmp:rw,size=268435456',
                '--mount', 'type=bind,source=' + str(ROOT.parent) + ',target=/phase,readonly',
                '--mount', 'type=bind,source=' + str(ROOT / 'work') + ',target=/phase/haystack_rasa/work',
                '--env', 'PYTHONPATH=/phase/haystack_rasa/rasa_deps',
                '--env', 'RASA_TELEMETRY_ENABLED=false', '--env', 'CUDA_VISIBLE_DEVICES=-1',
                '--env', 'TF_CPP_MIN_LOG_LEVEL=3', '--env', 'OMP_NUM_THREADS=1',
                '--env', 'OPENBLAS_NUM_THREADS=1', '--env', 'MKL_NUM_THREADS=1',
                '--env', 'PYTHONDONTWRITEBYTECODE=1', '--entrypoint', 'python', IMAGE,
                '/phase/haystack_rasa/rasa_worker.py', '--task', task_id,
                '--state', state, '--pass-index', str(pass_index), '--frame', frame,
                '--request-label', label, '--output', '/phase/haystack_rasa/' + relative_output]
    reservation = {'event': 'RESERVED', 'at_utc': datetime.now(timezone.utc).isoformat(),
                   'case_id': case_id, 'task_id': task_id, 'state': state,
                   'pass_index': pass_index, 'frame': frame, 'label': label,
                   'case_attempt': spent + 1, 'command': argv, 'timeout_seconds': 180,
                   'root_reservation_path': str(root_reservation_path),
                   'root_reservation_sha256': sha(root_reservation_path),
                   'execution_freeze_sha256': sha(ROOT / 'EXECUTION_FREEZE.json')}
    append(ledger, reservation)
    environment = os.environ.copy()
    for key in list(environment):
        if any(part in key.upper() for part in ('API_KEY', 'ACCESS_TOKEN', 'AUTH_TOKEN', 'OPENAI', 'ANTHROPIC')):
            environment.pop(key, None)
    started = time.perf_counter()
    timed_out = False
    try:
        process = subprocess.run(argv, cwd=ROOT, env=environment, capture_output=True, timeout=180)
        stdout, stderr, code = process.stdout, process.stderr, process.returncode
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, code, timed_out = exc.stdout or b'', exc.stderr or b'', -998, True
        if container_name:
            cleanup = subprocess.run(['docker', 'rm', '--force', container_name], capture_output=True, timeout=20)
            stderr += b'\nOWNED_CONTAINER_TIMEOUT_CLEANUP\n' + cleanup.stdout + cleanup.stderr
    except Exception as exc:
        stdout, stderr, code = b'', repr(exc).encode('utf-8'), -999
    (directory / 'stdout.txt').write_bytes(stdout)
    (directory / 'stderr.txt').write_bytes(stderr)
    raw = read(output) if output.exists() else None
    settlement = {**reservation, 'event': 'SETTLED',
                  'finished_at_utc': datetime.now(timezone.utc).isoformat(),
                  'controller_seconds': time.perf_counter() - started, 'return_code': code,
                  'timed_out': timed_out, 'raw_relative_path': relative_output,
                  'raw_sha256': sha(output) if output.exists() else None,
                  'stdout_sha256': sha(directory / 'stdout.txt'),
                  'stderr_sha256': sha(directory / 'stderr.txt'),
                  'contract_pass': raw.get('contract_pass') if raw else None,
                  'unhandled_exception': raw.get('unhandled_exception') if raw else 'NO_RECEIPT'}
    receipt = directory / 'DISPATCH_RECEIPT.json'
    receipt.write_text(json.dumps(settlement, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    append(ledger, settlement)
    if code or timed_out or not raw or raw['unhandled_exception'] or raw.get('guard_attempts'):
        raise RuntimeError('Retained native startup/dispatch/guard failure: ' + str(receipt))
    source = ROOT / case['source_roots'][state]
    for name, digest in raw['executed_source_sha256'].items():
        key = case['source_roots'][state] + '/' + name
        if frozen['bound_file_sha256'][key] != digest or sha(source / name) != digest:
            raise ValueError('Executed source differs from frozen production: ' + name)
    normalized = {key: raw.get(key, 0.0) for key in (
        'case_id', 'task_id', 'state', 'pass_index', 'contract_pass', 'elapsed_seconds',
        'native_setup_seconds', 'startup_seconds', 'feature_seconds', 'checker_seconds',
        'response_serialization_seconds', 'native_cleanup_seconds', 'research_hash_seconds')}
    normalized.update({'record_id': hashlib.sha256((case_id + ':' + label).encode('utf-8')).hexdigest(),
                       'observed_dependency_tokens': raw['observed_dependency_tokens'],
                       'raw_relative_path': output.relative_to(ROOT.parent).as_posix(),
                       'owner_raw_relative_path': relative_output, 'raw_sha256': sha(output),
                       'receipt_relative_path': receipt.relative_to(ROOT.parent).as_posix(),
                       'receipt_path': str(receipt),
                       'receipt_sha256': sha(receipt), 'frame': frame,
                       'controller_seconds': settlement['controller_seconds']})
    return normalized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('case-id', 'task-id', 'state', 'label', 'frame', 'root-reservation'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--pass-index', required=True, type=int)
    args = parser.parse_args()
    result = dispatch_task(case_id=args.case_id, task_id=args.task_id, state=args.state,
                           pass_index=args.pass_index, label=args.label, frame=args.frame,
                           root_reservation_path=args.root_reservation)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
