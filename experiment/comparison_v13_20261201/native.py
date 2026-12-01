"""Root physical dispatcher for the separately frozen v13 native campaign.

This controller never chooses a test using its current/future reference output.
The bank scheduler and fresh-policy scheduler call it only for selected inputs.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import runpy
import subprocess
import time
import traceback

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


class Dispatcher:
    def __init__(self):
        self.meter = runpy.run_path(str(ROOT / 'meter.py'))
        self.ready, _ = self.meter['authority']()
        self.commands = runpy.run_path(str(ROOT / 'vanna/commands.py'))
        self.normalizer = runpy.run_path(str(ROOT / 'vanna/normalize.py'))
        self.hr = runpy.run_path(str(ROOT / 'haystack_rasa/dispatch.py'))

    def check_owner(self, owner, full=False):
        if owner == 'haystack_rasa':
            self.hr['check_bindings'](full)
            return
        base = ROOT / 'vanna'
        frozen = read(base / 'EXECUTION_FREEZE.json')
        for name, expected in frozen['root_authority_sha256'].items():
            if sha(ROOT / name) != expected:
                raise ValueError('Vanna root authority changed: ' + name)
        for name, expected in frozen['bound_files'].items():
            if sha(base / name) != expected:
                raise ValueError('Vanna frozen code/input changed: ' + name)
        if full:
            assets = read(base / 'FINAL_ASSET_MANIFEST.json')
            for name, expected in assets['files'].items():
                if sha(base / name) != expected:
                    raise ValueError('Vanna runtime/source changed: ' + name)

    def run(self, case_id, task_id, state, pass_index, *, purpose, collection_phase, operation_id):
        owner = self.ready['case_catalog'][case_id]['owner']
        self.check_owner(owner, False)
        reservation = self.meter['reserve'](case_id, task_id, state, pass_index,
            purpose=purpose, collection_phase=collection_phase, operation_id=operation_id, owner=owner)
        if owner == 'haystack_rasa':
            try:
                row = self.hr['dispatch_task'](case_id=case_id, task_id=task_id,
                    state=state, pass_index=pass_index, label=operation_id,
                    frame='bank' if collection_phase == 'bank' else 'live',
                    root_reservation_path=reservation['reservation_path'])
            except Exception as error:
                self.meter['settle'](reservation, return_code=-999,
                    extra={'classification': 'RETAINED_NATIVE_COLLECTION_INCIDENT', 'exception': repr(error)})
                raise
            settlement = self.meter['settle'](reservation, row['receipt_path'],
                extra={'raw_sha256': row['raw_sha256'], 'contract_pass': row['contract_pass']})
            row['root_dispatch_id'] = reservation['dispatch_id']
            row['root_settlement_sha256'] = settlement['event_sha256']
            return row

        directory = ROOT / 'vanna/work' / collection_phase / case_id / reservation['dispatch_id']
        directory.mkdir(parents=True, exist_ok=False)
        output = directory / 'result.json'
        command = self.commands['worker_command'](case_id, task_id, state, pass_index, output,
            collection_phase=collection_phase, dispatch_id=reservation['dispatch_id'],
            reservation_path=reservation['reservation_path'])
        environment = os.environ.copy()
        for name in list(environment):
            if any(token in name.upper() for token in ('API_KEY', 'ACCESS_TOKEN', 'AUTH_TOKEN', 'OPENAI', 'ANTHROPIC')):
                environment.pop(name, None)
        environment.update({'PYTHONDONTWRITEBYTECODE': '1', 'HF_HUB_OFFLINE': '1',
            'TRANSFORMERS_OFFLINE': '1', 'ANONYMIZED_TELEMETRY': 'False'})
        started = time.perf_counter()
        timeout = False
        try:
            process = subprocess.run(command, cwd=ROOT, env=environment,
                capture_output=True, timeout=reservation['timeout_seconds'])
            stdout, stderr, code = process.stdout, process.stderr, process.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr, code, timeout = error.stdout or b'', error.stderr or b'', -998, True
        except Exception as error:
            stdout, stderr, code = b'', traceback.format_exc().encode('utf-8'), -999
        elapsed = time.perf_counter() - started
        (directory / 'stdout.txt').write_bytes(stdout)
        (directory / 'stderr.txt').write_bytes(stderr)
        raw = read(output) if output.is_file() else None
        controller = {'at_utc': utc(), 'dispatch_id': reservation['dispatch_id'],
            'command': command, 'return_code': code, 'timed_out': timeout,
            'controller_seconds': elapsed, 'stdout_sha256': sha(directory / 'stdout.txt'),
            'stderr_sha256': sha(directory / 'stderr.txt'),
            'root_reservation_event_sha256': reservation['event_sha256'],
            'raw_sha256': sha(output) if output.is_file() else None,
            'unhandled_exception': raw.get('unhandled_exception') if raw else 'NO_NATIVE_RECEIPT'}
        receipt = directory / 'DISPATCH_RECEIPT.json'
        receipt.write_text(json.dumps(controller, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        settlement = self.meter['settle'](reservation, output if output.is_file() else receipt,
            return_code=code, timed_out=timeout,
            extra={'controller_receipt_relative_path': receipt.relative_to(ROOT).as_posix(),
                'controller_receipt_sha256': sha(receipt), 'controller_seconds': elapsed})
        if code or timeout or raw is None or raw['unhandled_exception'] is not None or not raw['environment_integrity_pass']:
            raise RuntimeError('Retained native environment/dispatch failure: ' + str(receipt))
        assets = read(ROOT / 'vanna/FINAL_ASSET_MANIFEST.json')['files']
        for name, expected in raw['executed_file_sha256'].items():
            if assets.get(name) != expected:
                raise ValueError('Executed Vanna/runtime source was not frozen: ' + name)
        row = self.normalizer['normalize_record'](output, settlement, ROOT)
        row.update({'root_dispatch_id': reservation['dispatch_id'],
            'root_settlement_sha256': settlement['event_sha256'],
            'receipt_digest_kind': 'canonical_root_settlement_event',
            'controller_receipt_relative_path': receipt.relative_to(ROOT).as_posix(),
            'controller_receipt_sha256': sha(receipt),
            'controller_seconds': elapsed, 'collection_phase': collection_phase})
        return row
