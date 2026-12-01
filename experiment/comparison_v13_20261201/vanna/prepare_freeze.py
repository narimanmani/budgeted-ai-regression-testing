"""Bind copied source/runtime assets and new Vanna comparison code before use.

No application imports or target executions. Root READY_FREEZE is additionally
required before any target dispatch; this case commitment alone is not consent.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'FINAL_ASSET_MANIFEST.json'


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def put(path, data):
    if path.exists():
        raise FileExistsError('Preserve the existing freeze')
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def verify_assets():
    value = json.loads(ASSETS.read_text(encoding='utf-8'))
    for name, digest in value['files'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('Bound asset changed: ' + name)
    return len(value['files'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--assets-only', action='store_true')
    args = parser.parse_args()
    if args.verify:
        print(json.dumps({'verified_files': verify_assets(), 'native_calls': 0}))
        return
    if not (ROOT.parent / 'PROTOCOL.json').is_file():
        raise FileNotFoundError('Common prospective protocol must exist')
    if not args.assets_only and not (ROOT.parent / 'CASE_ACTIVATIONS.json').is_file():
        raise FileNotFoundError('Root case activation must exist before case freeze')
    if ASSETS.exists():
        verify_assets()
        assets = json.loads(ASSETS.read_text(encoding='utf-8'))['files']
    else:
        assets = {}
        for prefix in ('runtime_memory', 'runtime_flask', 'sources'):
            for path in sorted((ROOT / prefix).rglob('*')):
                if path.is_file():
                    assets[path.relative_to(ROOT).as_posix()] = sha(path)
        put(ASSETS, {
            'schema_version': 'v13-vanna-copied-source-runtime-closure-1',
            'created_at_utc': datetime.now(timezone.utc).isoformat(), 'files': assets,
            'env_files': sum(name.startswith(('runtime_memory/', 'runtime_flask/')) for name in assets),
            'source_files': sum(name.startswith('sources/') for name in assets),
            'all_assets_are_new_copies_prior_sources_unchanged': True})
    if args.assets_only:
        print(json.dumps({'status': 'ASSETS_BOUND_NO_TARGET_CALLS', 'asset_files': len(assets), 'native_calls': 0}))
        return
    code = ('SUITES.json', 'contracts.py', 'worker.py', 'commands.py', 'prepare_freeze.py', 'SOURCE_PROVENANCE.json', 'TASK_ID_ASSIGNMENT.json', 'FINAL_ASSET_MANIFEST.json')
    authority = {name: sha(ROOT.parent / name) for name in ('PROTOCOL.json', 'CASE_ACTIVATIONS.json')}
    put(ROOT / 'EXECUTION_FREEZE.json', {
        'schema_version': 'v13-vanna-native-execution-freeze-1',
        'frozen_at_utc': datetime.now(timezone.utc).isoformat(),
        'bound_files': {name: sha(ROOT / name) for name in code},
        'root_authority_sha256': authority, 'native_target_calls_before_freeze': 0,
        'asset_manifest_files': len(assets), 'planned_bank_requests': 126,
        'runtime_scope': 'New source-only Windows CPython3.12.10 runtime copies with copied bytecode excluded. Initial prep copies are unused. Host standard library/base interpreter and OS remain declared external runtime dependencies.',
        'dispatch_requires_root_ready_freeze': True})
    print(json.dumps({'status': 'VANNA_CASE_BINDINGS_READY_ROOT_READY_REQUIRED',
                      'freeze_sha256': sha(ROOT / 'EXECUTION_FREEZE.json'),
                      'asset_files': len(assets), 'native_calls': 0}))


if __name__ == '__main__':
    main()
