"""Append-only physical native-attempt meter shared by all v13 collectors.

Every native task reserves here before dispatch. Local owner ledgers mirror,
rather than add to, this logical invocation. No reservation can be refunded.
"""
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from collections import Counter
import argparse
import hashlib
import json
import os
import time

ROOT = Path(__file__).resolve().parent
METER = ROOT / 'METER'
LEDGER = METER / 'NATIVE_LEDGER.jsonl'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def locked():
    METER.mkdir(exist_ok=True)
    lock = METER / '.append-lock'
    deadline = time.monotonic() + 45
    while True:
        try:
            lock.mkdir()
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError('Physical native ledger is locked; no dispatch authorized')
            time.sleep(.03)
    try:
        yield
    finally:
        lock.rmdir()


def rows():
    values = [json.loads(line) for line in LEDGER.read_text(encoding='utf-8').splitlines()] if LEDGER.exists() else []
    previous = None
    for value in values:
        item = dict(value)
        observed = item.pop('event_sha256')
        if item['previous_event_sha256'] != previous or digest(item) != observed:
            raise ValueError('Native ledger hash chain differs')
        previous = observed
    return values


def append(value, previous):
    value = {**value, 'previous_event_sha256': previous}
    value['event_sha256'] = digest(value)
    with LEDGER.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(value, sort_keys=True) + '\n')
        handle.flush()
        os.fsync(handle.fileno())
    return value


def authority():
    ready_path = ROOT / 'READY_FREEZE.json'
    if not ready_path.is_file():
        raise ValueError('Root READY_FREEZE is absent; native dispatch is prohibited')
    ready = read(ready_path)
    if ready['common_protocol_sha256'] != file_sha(ROOT / 'PROTOCOL.json'):
        raise ValueError('Common prospective protocol changed')
    for name, expected in ready['root_code_sha256'].items():
        if file_sha(ROOT / name) != expected:
            raise ValueError('Frozen root code changed: ' + name)
    for name, expected in ready['execution_binding_sha256'].items():
        if file_sha(ROOT / name) != expected:
            raise ValueError('Frozen execution manifest changed: ' + name)
    return ready, file_sha(ready_path)


def reserve(case_id, task_id, state, pass_index, *, purpose='bank', collection_phase='bank', operation_id, owner):
    ready, ready_sha = authority()
    protocol = read(ROOT / 'PROTOCOL.json')
    catalog = ready['case_catalog'][case_id]
    if task_id not in catalog['task_ids'] or state not in ('fixed', 'buggy') or pass_index not in (0, 1, 2):
        raise ValueError('Unregistered native input/state/pass')
    if collection_phase not in ('bank', 'confirmation') or purpose not in ('bank', 'profile', 'selected'):
        raise ValueError('Unregistered native collection role')
    if owner != catalog['owner'] or not operation_id:
        raise ValueError('Wrong native owner or empty invocation identity')
    with locked():
        old = rows()
        reserved = [row for row in old if row['event'] == 'RESERVED']
        if any(row['operation_id'] == operation_id for row in reserved):
            raise ValueError('Native operation was already reserved; retain old attempt')
        if len(reserved) >= protocol['resources']['maximum_target_native_attempts_phase']:
            raise ValueError('Physical phase native-attempt cap exhausted')
        case_spent = sum(row['case_id'] == case_id for row in reserved)
        if case_spent >= protocol['resources']['maximum_target_attempts_per_case']:
            raise ValueError('Physical case native-attempt cap exhausted')
        if collection_phase == 'bank' and any(row['collection_phase'] == 'bank' and
                (row['case_id'], row['task_id'], row['state'], row['pass_index']) == (case_id, task_id, state, pass_index)
                for row in reserved):
            raise ValueError('Bank cell already reserved; a replacement needs a prospective amendment')
        identity = 'V13U' + str(len(reserved) + 1).zfill(6)
        value = append({'event': 'RESERVED', 'at_utc': utc(), 'dispatch_id': identity,
            'case_id': case_id, 'task_id': task_id, 'state': state, 'pass_index': pass_index,
            'purpose': purpose, 'collection_phase': collection_phase, 'operation_id': operation_id,
            'owner': owner, 'phase_reserved_count': len(reserved) + 1, 'case_reserved_count': case_spent + 1,
            'ready_freeze_sha256': ready_sha, 'common_protocol_sha256': file_sha(ROOT / 'PROTOCOL.json'),
            'timeout_seconds': protocol['resources']['worker_timeout_seconds']}, old[-1]['event_sha256'] if old else None)
        receipt = METER / 'reservations' / (identity + '.json')
        receipt.parent.mkdir(exist_ok=True)
        with receipt.open('x', encoding='utf-8') as handle:
            handle.write(json.dumps(value, indent=2, sort_keys=True) + '\n')
        return {**value, 'reservation_path': str(receipt)}


def validate_reservation(path, *, case_id, task_id, state, pass_index):
    ready, ready_sha = authority()
    path = Path(path).resolve()
    if not path.is_relative_to((METER / 'reservations').resolve()):
        raise ValueError('Native reservation is outside the root meter')
    value = read(path)
    clean = dict(value)
    observed = clean.pop('event_sha256')
    if observed != digest(clean) or value['event'] != 'RESERVED' or value['ready_freeze_sha256'] != ready_sha:
        raise ValueError('Native reservation/authority differs')
    if (value['case_id'], value['task_id'], value['state'], value['pass_index']) != (case_id, task_id, state, pass_index):
        raise ValueError('Native reservation does not match worker input')
    # A reservation cannot be executed again once a settlement exists.
    with locked():
        old = rows()
        if not any(row['event'] == 'RESERVED' and row['event_sha256'] == value['event_sha256'] for row in old):
            raise ValueError('Native reservation is not in the physical ledger')
        if any(row['event'] == 'SETTLED' and row['dispatch_id'] == value['dispatch_id'] for row in old):
            raise ValueError('Native reservation already settled')
    return value


def settle(reservation, receipt_path=None, *, return_code=0, timed_out=False, extra=None):
    dispatch_id = reservation['dispatch_id']
    path = Path(receipt_path).resolve() if receipt_path else None
    if path and not path.is_relative_to(ROOT):
        raise ValueError('Native output must stay in the new phase workspace')
    with locked():
        old = rows()
        prior = [row for row in old if row['event'] == 'RESERVED' and row['dispatch_id'] == dispatch_id]
        if len(prior) != 1 or any(row['event'] == 'SETTLED' and row['dispatch_id'] == dispatch_id for row in old):
            raise ValueError('Missing or already settled physical native reservation')
        if prior[0]['event_sha256'] != reservation['event_sha256']:
            raise ValueError('Parent reservation hash differs')
        return append({'event': 'SETTLED', 'at_utc': utc(), 'dispatch_id': dispatch_id,
            'case_id': prior[0]['case_id'], 'collection_phase': prior[0]['collection_phase'],
            'reservation_event_sha256': prior[0]['event_sha256'], 'return_code': return_code,
            'timed_out': bool(timed_out), 'receipt_relative_path': path.relative_to(ROOT).as_posix() if path else None,
            'receipt_sha256': file_sha(path) if path and path.is_file() else None,
            'extra': extra or {}}, old[-1]['event_sha256'])


def status():
    with locked():
        old = rows()
    reserved = [row for row in old if row['event'] == 'RESERVED']
    settled = [row for row in old if row['event'] == 'SETTLED']
    return {'reserved': len(reserved), 'settled': len(settled),
        'pending': sorted({r['dispatch_id'] for r in reserved} - {r['dispatch_id'] for r in settled}),
        'cases': dict(Counter(row['case_id'] for row in reserved)),
        'phases': dict(Counter(row['collection_phase'] for row in reserved)),
        'ledger_sha256': file_sha(LEDGER) if LEDGER.exists() else None}


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(status(), indent=2, sort_keys=True))
