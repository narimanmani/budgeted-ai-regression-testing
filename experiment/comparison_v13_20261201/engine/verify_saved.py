"""Reconstruct sealed comparison choices/costs with recorded processing-time charges.

No application import, target execution, model call or fresh processing-time bit-identity
claim. The original trajectory's identity/input-bound processing-time tape is evidence,
not a new timing measurement. Native source/contract/provenance verification
belongs to the collectors and root artifact verifier.
"""
from collections import Counter
import argparse
import gzip
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('v13_sealed_reconstruction', Path(__file__).with_name('replay.py'))
engine = importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)


def reconstruct(original, bank, protocol):
    identity = original['identity']; processing = original['processing_measurements']
    expected_sha = engine.digest({'identity': identity, 'charges': processing, 'bindings': original['processing_charge_bindings']})
    engine.require(expected_sha == original['processing_measurements_sha256'], 'Recorded processing-time tape identity/binding hash mismatch')
    engine.require(original['trajectory_id'] == engine.digest(identity), 'Trajectory identity digest mismatch')
    observations = iter(original.get('live_observations', [])); seen = []
    def saved_callback(cid, state, task, p, purpose, operation_id):
        try:
            observation = next(observations)
        except StopIteration as exc:
            raise engine.ReplayProtocolError('Missing sealed fresh observation') from exc
        engine.require(observation['operation_id'] == operation_id, 'Fresh recorded operation order/identity changed')
        seen.append(operation_id)
        row = observation['record']
        engine.require((row['case_id'], row['state'], row['task_id'], row['pass_index']) == (cid, state, task, p),
                       'Sealed callback record mismatch')
        return row
    kwargs = {key: identity[key] for key in ('case_id', 'method', 'native_pass', 'frame', 'budget_level',
             'impact_level', 'judgment_channel', 'profile_reuse', 'endpoint_reuse', 'mask_seed', 'ranking_seed', 'episodes')}
    rebuilt = engine.run_trajectory(bank, protocol, **kwargs, budget_override=original['budget'],
        recorded_processing=processing, native_callback=saved_callback if identity['fresh_native_bridge'] else None,
        callback_kind='saved_live_reconstruction', recorded_processing_clock=original['processing_clock'])
    if identity['fresh_native_bridge']:
        engine.require(len(seen) == len(original['live_observations']), 'Unused sealed fresh observation')
    ignored = {'callback_kind', 'new_native_calls_by_recorded_replay'}
    a = {key: value for key, value in original.items() if key not in ignored}
    b = {key: value for key, value in rebuilt.items() if key not in ignored}
    engine.require(a == b, 'Sealed-choice, budget, receipt, history or outcome reconstruction differs')
    return rebuilt


def verify(bank_data, protocol, trajectories):
    bank = engine.BankIndex(bank_data); counts = Counter(); seen = set()
    opener = gzip.open if str(trajectories).endswith('.gz') else open
    with opener(trajectories, 'rt', encoding='utf-8') as handle:
        for line in handle:
            original = json.loads(line)
            engine.require(original['trajectory_id'] not in seen, 'Duplicate sealed trajectory')
            seen.add(original['trajectory_id'])
            rebuilt = reconstruct(original, bank, protocol)
            counts['trajectories_reconstructed'] += 1
            counts['decisions_reconstructed'] += len(rebuilt['episodes'])
            counts['processing_charges_reconstructed'] += len(rebuilt['processing_measurements'])
            counts['original_fresh_bridge_trajectories'] += int(rebuilt['identity']['fresh_native_bridge'])
    return {'status': 'PASS_SEALED_COMPARISON_RECONSTRUCTION', **counts,
        'bank_physical_records': bank.raw_count, 'distinct_upstream_cases': len(bank.cases),
        'new_application_imports_or_native_or_model_calls': 0,
        'fresh_processing_bit_identity_claimed': False,
        'scope': 'Original sealed processing-time measurements, frozen native bank and public scheduler inputs reconstruct decisions/costs/history/metrics. This is not a fresh native replication or scientific validity proof.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--protocol', type=Path, required=True)
    p.add_argument('--trajectories', type=Path, required=True)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Choose a fresh saved-verification destination')
    result = verify(json.loads(args.bank.read_text(encoding='utf-8')),
                    json.loads(args.protocol.read_text(encoding='utf-8')), args.trajectories)
    text = json.dumps(result, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(text, encoding='utf-8')
    print(text, end='')
