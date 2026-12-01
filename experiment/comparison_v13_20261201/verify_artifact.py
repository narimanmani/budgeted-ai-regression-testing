"""Verify distributed saved evidence; never execute an application or native task.

Optional full reconstruction replays scheduler logic with sealed native outputs
and recorded processing charges. This is not native experiment reproduction.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import runpy
import time
from collections import Counter

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_ledger(rows, protocol):
    reservations = [row for row in rows if row['event'] == 'RESERVED']
    settlements = [row for row in rows if row['event'] == 'SETTLED']
    reserved = {row['dispatch_id']: row for row in reservations}
    settled = {row['dispatch_id']: row for row in settlements}
    require(len(reserved) == len(reservations) and len(settled) == len(settlements), 'Duplicate physical dispatch/settlement identity')
    require(set(reserved) == set(settled), 'Incomplete physical ledger')
    require(all(row['return_code'] == 0 and not row['timed_out'] for row in settled.values()),
            'Retained physical incident requires explicit report')
    require(len(reserved) <= protocol['resources']['maximum_target_native_attempts_phase'], 'Physical phase cap exceeded')
    counts = Counter(row['case_id'] for row in reservations)
    require(all(n <= protocol['resources']['maximum_target_attempts_per_case'] for n in counts.values()), 'Physical case cap exceeded')
    for identity, row in settled.items():
        require(row['reservation_event_sha256'] == reserved[identity]['event_sha256'], 'Settlement lost reservation binding')
    return reserved, settled


def validate_fresh_cell(case_id, method, bank, protocol, original, stability, observations, reserved, settled, fresh_ids):
    identity = original['identity']; design = protocol['fresh_confirmation']
    require(identity['fresh_native_bridge'] and identity['case_id'] == case_id and identity['method'] == method,
            'Fresh trajectory identity changed')
    require(identity['frame'] == 'requests' and identity['episodes'] == design['episodes']
            and identity['impact_level'] == design['impact_level'] and identity['judgment_channel'] == design['judgment_channel']
            and identity['profile_reuse'] == design['profile_reuse'] and identity['endpoint_reuse'] == design['endpoint_reuse'],
            'Fresh trajectory differs from prospectively fixed confirmation conditions')
    expected_budget = design['native_request_budget_multiplier'] * len(bank.cases[case_id]['task_ids'])
    require(original['budget'] == expected_budget, 'Fresh matched budget changed')
    require(stability['case_id'] == case_id and stability['method'] == method, 'Fresh stability identity changed')
    require(stability['all_selected_contract_outcomes_match_bank'], 'Fresh contract instability retained')
    require(original['live_callback_calls'] == stability['observation_count'] == len(observations), 'Missing fresh callback')
    require(stability['matching_observations'] == len(observations) <= expected_budget, 'Fresh stability/count budget mismatch')
    embedded = original['live_observations']
    require(len(embedded) == len(observations), 'Embedded fresh observations differ from collector ledger')
    for observation, saved in zip(observations, embedded):
        record = observation['record']; dispatch = record['root_dispatch_id']
        require(observation['operation_id'] == saved['operation_id'] and record == saved['record'],
                'Fresh trajectory and actual collector observations disagree')
        require(record['case_id'] == case_id and dispatch in reserved and dispatch not in fresh_ids,
                'Duplicate/unmetered or wrong-case fresh callback')
        reservation = reserved[dispatch]
        require(reservation['collection_phase'] == 'confirmation', 'Bank masquerades as fresh')
        require((reservation['case_id'], reservation['state'], reservation['task_id'], reservation['pass_index']) ==
                (case_id, record['state'], record['task_id'], record['pass_index']), 'Fresh reservation/input mismatch')
        require(reservation['purpose'] == observation['purpose'] and reservation['operation_id'] == 'confirmation:' + observation['operation_id'],
                'Fresh callback purpose/operation identity mismatch')
        require(record['root_settlement_sha256'] == settled[dispatch]['event_sha256'], 'Fresh normalized row lost physical settlement binding')
        reference = bank.record(case_id, record['state'], record['task_id'], record['pass_index'])
        require(reference['contract_pass'] == record['contract_pass'], 'Fresh output differs from bank')
        fresh_ids.add(dispatch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-reconstruction', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Use a fresh verification output')
    started = time.perf_counter()
    manifest = read(ROOT / 'ARTIFACT_MANIFEST.json')
    for name, expected in manifest['files'].items():
        require(not Path(name).is_absolute() and '..' not in Path(name).parts and ':' not in name and '\\' not in name,
                'Unsafe manifest entry')
        path = (ROOT / name).resolve()
        require(path.is_relative_to(ROOT.resolve()), 'Manifest entry leaves artifact root')
        require(path.is_file() and sha(path) == expected['sha256'] and path.stat().st_size == expected['bytes'],
                'Distributed file changed or missing: ' + name)
    meter = runpy.run_path(str(ROOT / 'meter.py'))
    meter['authority']()
    rows = meter['rows']()
    protocol = read(ROOT / 'EFFECTIVE_PROTOCOL.json')
    reserved, settled = validate_ledger(rows, protocol)
    owners = {}
    for owner in ('vanna', 'haystack_rasa'):
        owners[owner] = runpy.run_path(str(ROOT / owner / 'verify_saved.py'))['verify'](ROOT / owner)
    bank_data = read(ROOT / 'NATIVE_BANK.json')
    sealed = runpy.run_path(str(ROOT / 'engine/verify_saved.py'))
    bank = sealed['engine'].BankIndex(bank_data)
    native_bridge = 0
    fresh_ids = set()
    for case_id in bank.cases:
        for method in protocol['fresh_confirmation']['methods']:
            folder = ROOT / 'fresh_confirmation' / case_id / method
            original = read(folder / 'TRAJECTORY.json')
            stability = read(folder / 'STABILITY.json')
            sealed['reconstruct'](original, bank, protocol)
            observations = [json.loads(line) for line in (folder / 'ACTUAL_OBSERVATIONS.jsonl').read_text(encoding='utf-8').splitlines()]
            validate_fresh_cell(case_id, method, bank, protocol, original, stability, observations,
                                reserved, settled, fresh_ids)
            native_bridge += 1
    with (ROOT / 'replay_results/TRAJECTORY_METRICS.csv').open(newline='', encoding='utf-8') as handle:
        metrics = list(csv.DictReader(handle))
    require(len(metrics) == 46656 and len({row['trajectory_id'] for row in metrics}) == 46656,
            'Incomplete or duplicated recorded metric grid')
    require(sum(int(row['episodes']) for row in metrics) == 559872, 'Decision count changed')
    require(all(float(row['cost_native_requests']) <= float(row['budget']) for row in metrics if row['frame'] == 'requests'),
            'Request-matched trajectory exceeded budget')
    completion = read(ROOT / 'results/STUDY_COMPLETION.json')
    require(completion['total_actual_native_observations'] == len(reserved) == 264 + len(fresh_ids),
            'Physical collection and completion counts differ')
    full = None
    if args.full_reconstruction:
        full = sealed['verify'](bank_data, protocol, ROOT / 'replay_results/TRAJECTORIES.jsonl.gz')
    result = {'status': 'PASS_DISTRIBUTED_SAVED_EVIDENCE',
        'manifest_files_checked': len(manifest['files']),
        'manifest_bytes_checked': sum(item['bytes'] for item in manifest['files'].values()),
        'physical_attempts': len(reserved), 'fresh_physical_calls': len(fresh_ids),
        'fresh_sealed_trajectories_reconstructed': native_bridge,
        'recorded_metric_rows': len(metrics), 'owners': owners,
        'full_recorded_scheduler_reconstruction': full,
        'runtime_bytes_omitted_as_documented': True,
        'new_application_imports_or_native_or_model_calls': 0,
        'elapsed_verification_seconds': time.perf_counter() - started,
        'scope': 'Distributed saved bytes, native path/reference consistency and sealed choices; not a fresh native replication or proof of external guidance.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key != 'owners'}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
