"""Normalize actual Vanna receipts for the evaluator's private response bank.

No production imports or executions. This does not make records available to a
chooser: the root engine restricts its view to paid old-state scalar features.
"""
from pathlib import Path
import hashlib
import json
import math


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalize_record(raw_path, settlement, phase_root=None):
    raw_path = Path(raw_path).resolve()
    phase = Path(phase_root).resolve() if phase_root else Path(__file__).resolve().parent.parent
    raw = read(raw_path)
    if raw['unhandled_exception'] is not None or not raw['environment_integrity_pass']:
        raise ValueError('An environmental incident is not an admissible native bank observation')
    if not isinstance(settlement, dict):
        settlement = read(settlement)
    if settlement['event'] != 'SETTLED' or settlement['dispatch_id'] != raw['dispatch_id']:
        raise ValueError('Missing matching physical root settlement')
    if settlement['return_code'] != 0 or settlement['timed_out']:
        raise ValueError('A failed native dispatch cannot become a valid bank row')
    digest = sha(raw_path)
    if digest != settlement['receipt_sha256']:
        raise ValueError('The raw native receipt changed after settlement')
    fields = ('elapsed_seconds', 'native_setup_seconds', 'native_cleanup_seconds',
              'startup_seconds', 'feature_seconds', 'checker_seconds')
    for key in fields:
        if type(raw[key]) not in (int, float) or not math.isfinite(raw[key]) or raw[key] < 0:
            raise ValueError('Invalid measured duration: ' + key)
    if raw['elapsed_seconds'] <= 0:
        raise ValueError('The actual native public entry must have positive duration')
    return {'record_id': raw['dispatch_id'], 'case_id': raw['case_id'], 'task_id': raw['task_id'],
            'state': raw['state'], 'pass_index': raw['pass_index'],
            'contract_pass': raw['contract_pass'],
            **{key: raw[key] for key in fields},
            'observed_dependency_tokens': list(raw['observed_dependency_tokens']),
            'raw_sha256': digest, 'receipt_sha256': settlement['event_sha256'],
            'raw_relative_path': raw_path.relative_to(phase).as_posix(),
            'source_commit': raw['source_commit'],
            'native_operation_counts': {'public_memory_API_calls': len(raw['api_operations']),
                'in_process_HTTP_requests': 0 if raw['case_label'] == 'memory' else 1,
                'recorded_external_code_replies': len(raw['external_provider_replies']),
                'paid_provider_or_LLM_calls': 0},
            'instrumentation_scope': 'Native setup/entry/cleanup timers include call/exception tracing overhead. Feature normalization and checker are measured outside entry; imports/bootstrap are startup. Worker/meter/hash serialization overhead is separate.'}
