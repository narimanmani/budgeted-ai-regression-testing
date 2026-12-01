"""Package completed saved evidence without installed environments or rerunning it."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = ('vanna/env_flask/', 'vanna/env_memory/', 'vanna/runtime_flask/',
            'vanna/runtime_memory/', 'haystack_rasa/env/', 'haystack_rasa/env_clean/',
            'figures_replay_now/', 'figures_replay_now_v2/', 'figures_replay_verified/')


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve().is_relative_to(ROOT):
        raise ValueError('Choose a new archive outside the completed phase')
    completion = json.loads((ROOT / 'results/STUDY_COMPLETION.json').read_text(encoding='utf-8'))
    assert completion['fresh_policy_cells'] == 18 and completion['physical_attempts_pending'] == 0
    paths = []
    # Prune omitted runtimes before traversal, while retaining frozen Rasa deps
    # and their bytecode. Do not globally exclude __pycache__ from source/deps.
    for directory, subdirs, filenames in os.walk(ROOT):
        folder = Path(directory)
        for child in list(subdirs):
            prefix = (folder / child).relative_to(ROOT).as_posix() + '/'
            if any(prefix.startswith(value) for value in EXCLUDED):
                subdirs.remove(child)
            elif child in ('.append-lock', '.git'):
                raise ValueError('Unexpected mutable control directory: ' + prefix)
        for filename in filenames:
            path = folder / filename
            name = path.relative_to(ROOT).as_posix()
            if filename in ('.append-lock', '.git'):
                raise ValueError('Unexpected mutable control file: ' + name)
            if name != 'ARTIFACT_MANIFEST.json':
                paths.append((name, path))
    paths.sort(key=lambda item: item[0])
    manifest = {'schema': 'v13-distributed-saved-evidence-manifest-1',
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'files': {name: {'sha256': sha(path), 'bytes': path.stat().st_size} for name, path in paths},
        'excluded_directory_prefixes': list(EXCLUDED),
        'excluded_runtime_scope': 'Installed and unused environment copies, host Python and cached Docker image omitted. Frozen commitments, dependency manifests and preparation provenance retained. Intermediate replay-only figure folder omitted in favor of completed figures.',
        'manifest_self_hash': 'Manifest is included but cannot self-hash; external archive receipt supplies container SHA-256.',
        'new_native_or_model_calls': 0}
    manifest_path = ROOT / 'ARTIFACT_MANIFEST.json'
    if manifest_path.exists():
        raise FileExistsError('Preserve the original packaging commitment; use a new explicit package revision')
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, 'x', allowZip64=True, compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in [*paths, ('ARTIFACT_MANIFEST.json', manifest_path)]:
            compression = zipfile.ZIP_STORED if path.suffix.lower() in ('.gz', '.zip', '.png', '.pdf') else zipfile.ZIP_DEFLATED
            archive.write(path, arcname=name, compress_type=compression)
    print(json.dumps({'status': 'PACKAGED_COMPLETE_SAVED_EVIDENCE',
        'archive': str(args.output.resolve()), 'archive_bytes': args.output.stat().st_size,
        'archive_sha256': sha(args.output), 'manifest_files': len(paths),
        'manifest_bytes': sum(item['bytes'] for item in manifest['files'].values()),
        'new_native_or_model_calls': 0}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
