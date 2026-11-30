"""Verify the original public archive and reconstruct v10 in a fresh workspace.

python -I -B experiment/revision_v10/reproduce.py --output reproduced/revision-v10

Only the pinned, already-collected v9 evidence ZIP may be downloaded. The
subsequent analysis rejects network and child-process dispatch. No model,
container, application or new case is executed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import runpy
import shutil
import stat
import sys
import urllib.request
import zipfile

ARCHIVE_NAME = 'transfer_v9_evidence.zip'
ARCHIVE_SHA256 = '5928f3a9eabf7d846f9488a3a2c99878b62bcc2babff8d7559cc0cec7300765f'
ARCHIVE_URL = ('https://github.com/narimanmani/budgeted-ai-regression-testing/'
               'releases/download/v1.0.0/' + ARCHIVE_NAME)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe_member(info):
    name = info.filename
    raw_name = info.orig_filename
    path = PurePosixPath(name)
    if (not name or chr(92) in raw_name or ':' in name or path.is_absolute()
            or any(p in ('', '.', '..') for p in name.split('/'))
            or info.is_dir() or stat.S_ISLNK(info.external_attr >> 16)
            or info.file_size > 150 * 1024 * 1024):
        raise ValueError('Unsafe or unexpected evidence ZIP member: ' + name)
    return path


def verified_extract(archive_path, destination):
    if sha(archive_path) != ARCHIVE_SHA256:
        raise ValueError('The archive differs from the preserved v9 commitment')
    if destination.exists():
        raise FileExistsError('Use a fresh output directory; refusing to overwrite evidence')
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        names = [safe_member(i).as_posix() for i in infos]
        if len(names) > 20000 or len({n.casefold() for n in names}) != len(names):
            raise ValueError('Duplicate or oversized evidence ZIP inventory')
        if sum(i.file_size for i in infos) > 2 * 1024**3:
            raise ValueError('Evidence extraction exceeds the declared size bound')
        manifest = json.loads(archive.read('ARTIFACT_MANIFEST.json'))['files']
        if isinstance(manifest, list):
            manifest = {row['path']: row for row in manifest}
        if set(names) != set(manifest) | {'ARTIFACT_MANIFEST.json'}:
            raise ValueError('Original evidence inventory differs from its manifest')
        for name, item in manifest.items():
            payload = archive.read(name)
            if len(payload) != item['bytes'] or hashlib.sha256(payload).hexdigest() != item['sha256']:
                raise ValueError('Manifest-bound file differs: ' + name)
        if archive.testzip() is not None:
            raise ValueError('Evidence ZIP failed CRC verification')
        archive.extractall(destination)
    for name, item in manifest.items():
        if sha(destination.joinpath(*PurePosixPath(name).parts)) != item['sha256']:
            raise ValueError('Extracted evidence differs: ' + name)
    return {'archive_sha256': ARCHIVE_SHA256, 'original_files_verified': len(names),
            'manifest_bound_files_verified': len(manifest)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('reproduced/revision-v10'))
    parser.add_argument('--archive', type=Path, help='Existing original v9 release ZIP; otherwise locate or download its pinned bytes')
    args = parser.parse_args()
    code = Path(__file__).resolve().parent
    repository = code.parents[1]
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError('Use a fresh output directory: ' + str(output))
    if output == repository or output.is_relative_to(code) or output.is_relative_to(repository / 'experiment/runs/transfer_v9_20261101'):
        raise ValueError('Output must be separate from revision source and original evidence')
    archive = args.archive.resolve() if args.archive else None
    if archive is None:
        candidates = [repository / 'output' / ARCHIVE_NAME,
                      repository / 'downloads/archives' / ARCHIVE_NAME]
        archive = next((p for p in candidates if p.is_file()), candidates[-1])
        if not archive.is_file():
            archive.parent.mkdir(parents=True, exist_ok=True)
            if archive.exists():
                raise FileExistsError('Archive download target already exists')
            partial = archive.with_suffix('.zip.partial')
            if partial.exists():
                raise FileExistsError('Refusing to overwrite an existing partial archive')
            print('Downloading the pinned original evidence archive; no new observations are collected.', flush=True)
            with urllib.request.urlopen(ARCHIVE_URL, timeout=60) as response, partial.open('xb') as handle:
                shutil.copyfileobj(response, handle)
            if sha(partial) != ARCHIVE_SHA256:
                raise ValueError('Downloaded archive failed its original SHA-256 commitment')
            partial.rename(archive)
    staged = output / 'workspace'
    verified = verified_extract(archive, staged)
    staged_code = staged / 'experiment/revision_v10'
    staged_code.mkdir(parents=True)
    for source in sorted(code.iterdir()):
        if source.is_file() and (source.suffix == '.py' or source.name.endswith('DESIGN.json')):
            target = staged_code / source.name
            shutil.copyfile(source, target)
            if sha(source) != sha(target):
                raise ValueError('Staged revision source differs: ' + source.name)
    (output / 'ARCHIVE_VERIFICATION.json').write_text(json.dumps({
        'status': 'PASS', **verified,
        'staging': 'Original manifest-bound bytes preserved, with revision source added in a separate new directory',
        'download_is_existing_public_evidence_not_new_data': True,
        'new_native_requests': 0, 'new_model_calls': 0,
    }, indent=2) + '\n', encoding='utf-8')
    runner = staged_code / 'run_offline_revision.py'
    sys.argv = [str(runner), '--workspace', str(staged), '--outdir', str(output / 'results')]
    runpy.run_path(str(runner), run_name='__main__')
    print('Reconstruction complete in results/; original observations and native resources were not rerun.', flush=True)


if __name__ == '__main__':
    main()
