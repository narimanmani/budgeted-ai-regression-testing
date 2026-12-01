"""Build one frozen native command; root owns metering and process dispatch.

This module never launches an application or subprocess. The root controller
must reserve the task against the common meter before executing the command.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def worker_command(case_id, task_id, state, pass_index, output_path,
                   collection_phase='bank', dispatch_id=None, reservation_path=None):
    suites = json.loads((ROOT / 'SUITES.json').read_text(encoding='utf-8'))
    matches = [(label, case) for label, case in suites['cases'].items() if case['case_id'] == case_id]
    if len(matches) != 1:
        raise ValueError('Unknown frozen Vanna case')
    label, case = matches[0]
    if task_id not in {task['task_id'] for task in case['tasks']} or state not in ('fixed', 'buggy'):
        raise ValueError('Unknown frozen task or source state')
    if collection_phase not in ('bank', 'confirmation'):
        raise ValueError('Unknown collection phase')
    if collection_phase == 'bank' and pass_index not in (0, 1, 2):
        raise ValueError('The bank has exactly three frozen passes')
    if reservation_path is None or dispatch_id is None:
        raise ValueError('A real root reservation and dispatch identity are required')
    output = Path(output_path).resolve()
    if not output.is_relative_to(ROOT.parent) or output.exists():
        raise ValueError('Use a new evidence destination inside this comparison phase')
    command = [str(ROOT / case['environment'] / 'Scripts/python.exe'), '-I', '-B',
               str(ROOT / 'worker.py'), '--case', label, '--task', task_id,
               '--state', state, '--pass-index', str(pass_index),
               '--collection-phase', collection_phase, '--output', str(output),
               '--reservation', str(reservation_path)]
    if dispatch_id is not None:
        command += ['--dispatch-id', str(dispatch_id)]
    return command


def public_catalog():
    """Only identities, source scopes and public task IDs; no reference labels."""
    suites = json.loads((ROOT / 'SUITES.json').read_text(encoding='utf-8'))
    return [{'case_id': case['case_id'], 'codebase': case['codebase'],
             'task_ids': [task['task_id'] for task in case['tasks']],
             'commits': case['commits'], 'changed_tokens': case['changed_tokens']}
            for case in suites['cases'].values()]
