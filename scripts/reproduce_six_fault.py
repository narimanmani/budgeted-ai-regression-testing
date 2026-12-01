"""Verify the pinned six-fault release without executing native applications.

Default: verify the complete archive, saved native contracts and all 18 sealed
fresh policy trajectories. --full-reconstruction also reconstructs the 46,656
recorded trajectories using their original measured processing-time charges.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import stat
import sys
import urllib.request
import zipfile

ARCHIVE_NAME = 'TOSEM_Six_Fault_Comparison_2026-12-01.zip'
ARCHIVE_BYTES = 675162400
ARCHIVE_SHA256 = 'ce44a82560752e93a2ede5fdcdc4ddf78f924378291b500123969a1f94f510f1'
ARCHIVE_URL = ('https://github.com/narimanmani/budgeted-ai-regression-testing/'
               'releases/download/v1.2.0/' + ARCHIVE_NAME)
MANIFEST_NAME = 'ARTIFACT_MANIFEST.json'
MANIFEST_SHA256 = 'd43d0dc4197e29f6cbf42a62f30058105481c9fce0b53270dbcb8629b2c800b4'
EXPECTED_MEMBERS = 11129
EXPECTED_MANIFEST_FILES = 11128
EXPECTED_DATA_BYTES = 888949291
MAX_MEMBER_BYTES = 650 * 1024**2  # The retained trajectory GZIP is 606,668,728 bytes.
MAX_TOTAL_BYTES = 1024**3
MAX_MANIFEST_BYTES = 16 * 1024**2
REJECTED_IMPORTS = {'vanna', 'haystack', 'rasa', 'chromadb', 'pandas', 'numpy',
                    'torch', 'transformers', 'llama_cpp', 'openai', 'anthropic',
                    'sentence_transformers', 'requests', 'httpx'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def require_archive_identity(path):
    path = Path(path)
    require(path.is_file(), 'The evidence archive is missing')
    require(path.stat().st_size == ARCHIVE_BYTES, 'Evidence archive byte length differs from v1.2.0')
    require(sha(path) == ARCHIVE_SHA256, 'Evidence archive SHA-256 differs from the pinned six-fault release')


def safe_member(info):
    name = info.filename
    raw = info.orig_filename
    path = PurePosixPath(name)
    require(name and name == raw and '\\' not in raw and ':' not in name
            and not path.is_absolute() and not info.is_dir()
            and all(part not in ('', '.', '..') for part in name.split('/')),
            'Unsafe evidence archive path')
    require(not stat.S_ISLNK(info.external_attr >> 16), 'Symbolic links are not evidence files')
    require(0 <= info.file_size <= MAX_MEMBER_BYTES, 'Evidence member exceeds its size bound')
    require(len(name) <= 1024 and all(not part.endswith((' ', '.')) for part in path.parts),
            'Noncanonical evidence filename')
    require(not any(ord(char) < 32 for char in name)
            and not any(re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', part,
                                    flags=re.IGNORECASE) for part in path.parts),
            'Reserved or control-character evidence filename')
    require(not info.flag_bits & 1, 'Encrypted files are not part of the evidence archive')
    return path


def validate_inventory(infos, manifest):
    names = [safe_member(info).as_posix() for info in infos]
    require(len(names) == EXPECTED_MEMBERS, 'Evidence archive member count differs')
    require(len({name.casefold() for name in names}) == len(names), 'Duplicate evidence archive paths')
    require(sum(info.file_size for info in infos) <= MAX_TOTAL_BYTES, 'Evidence extraction exceeds its total bound')
    files = manifest.get('files')
    require(isinstance(files, dict) and len(files) == EXPECTED_MANIFEST_FILES, 'Evidence file manifest is incomplete')
    require(set(names) == set(files) | {MANIFEST_NAME}, 'Archive and manifest inventories differ')
    for name, item in files.items():
        require(isinstance(item, dict) and isinstance(item.get('bytes'), int)
                and 0 <= item['bytes'] <= MAX_MEMBER_BYTES
                and re.fullmatch('[0-9a-f]{64}', item.get('sha256', '')) is not None,
                'Malformed evidence file commitment')
    require(sum(item['bytes'] for item in files.values()) == EXPECTED_DATA_BYTES, 'Manifest total byte count differs')
    sizes = {info.filename: info.file_size for info in infos}
    require(all(sizes[name] == item['bytes'] for name, item in files.items()), 'ZIP and manifest file lengths differ')
    return files


def verified_extract(archive_path, destination):
    """Stream files once; ZipFile checks CRC and this function checks SHA-256."""
    archive_path = Path(archive_path).resolve()
    destination = Path(destination).resolve()
    require_archive_identity(archive_path)
    if destination.exists():
        raise FileExistsError('Use a fresh extraction directory; evidence will not be overwritten')
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        candidates = [info for info in infos if info.filename == MANIFEST_NAME]
        require(len(candidates) == 1 and candidates[0].file_size <= MAX_MANIFEST_BYTES,
                'Missing or oversized evidence manifest')
        payload = archive.read(candidates[0])
        require(hashlib.sha256(payload).hexdigest() == MANIFEST_SHA256, 'Evidence manifest commitment differs')
        manifest = json.loads(payload)
        files = validate_inventory(infos, manifest)
        destination.mkdir(parents=True, exist_ok=False)
        for info in infos:
            relative = safe_member(info)
            target = destination.joinpath(*relative.parts)
            require(target.resolve().is_relative_to(destination), 'Evidence path escapes extraction')
            target.parent.mkdir(parents=True, exist_ok=True)
            expected = files.get(relative.as_posix())
            digest = hashlib.sha256()
            count = 0
            with archive.open(info) as source, target.open('xb') as output:
                for chunk in iter(lambda: source.read(1024 * 1024), b''):
                    output.write(chunk)
                    digest.update(chunk)
                    count += len(chunk)
            require(count == info.file_size, 'Extracted file length differs')
            if expected:
                require(count == expected['bytes'] and digest.hexdigest() == expected['sha256'],
                        'Extracted file differs from its saved commitment: ' + relative.as_posix())
            else:
                require(digest.hexdigest() == MANIFEST_SHA256, 'Extracted manifest differs')
    return {'archive_bytes': ARCHIVE_BYTES, 'archive_sha256': ARCHIVE_SHA256,
            'archive_members': EXPECTED_MEMBERS, 'manifest_files': len(files),
            'manifest_bytes': EXPECTED_DATA_BYTES, 'manifest_sha256': MANIFEST_SHA256,
            'zip_crc_and_file_sha256_checked': True}


def protected_output(output, repository):
    output, repository = Path(output).resolve(), Path(repository).resolve()
    protected = [repository / name for name in ('.git', 'experiment', 'scripts', 'docs', 'results', 'evidence')]
    require(output != repository and '.git' not in {part.casefold() for part in output.parts}
            and not any(output == folder or output.is_relative_to(folder) for folder in protected),
            'Output must be separate from repository source and evidence directories')
    if output.exists():
        raise FileExistsError('Use a new output directory; existing results will not be overwritten')
    return output


def locate_archive(repository, explicit=None):
    if explicit is not None:
        archive = Path(explicit).resolve()
        require_archive_identity(archive)
        return archive, False
    archive = repository / 'downloads/archives' / ARCHIVE_NAME
    if archive.exists():
        require_archive_identity(archive)
        return archive.resolve(), False
    archive.parent.mkdir(parents=True, exist_ok=True)
    partial = archive.with_name(archive.name + '.partial')
    if partial.exists():
        raise FileExistsError('An earlier partial download is retained; choose an explicit verified --archive')
    request = urllib.request.Request(ARCHIVE_URL, headers={
        'User-Agent': 'budgeted-ai-regression-testing-saved-verifier/1.2.0',
        'Accept': 'application/octet-stream'})
    print('Downloading the pinned six-fault evidence archive; no new observations are collected.', flush=True)
    count = 0
    progress = 0
    with urllib.request.urlopen(request, timeout=60) as response, partial.open('xb') as handle:
        for chunk in iter(lambda: response.read(1024 * 1024), b''):
            handle.write(chunk)
            count += len(chunk)
            require(count <= ARCHIVE_BYTES, 'Downloaded bytes exceed the pinned archive size')
            if count - progress >= 64 * 1024**2:
                print(f'Downloaded {count:,} of {ARCHIVE_BYTES:,} bytes.', flush=True)
                progress = count
    require_archive_identity(partial)
    if archive.exists():
        raise FileExistsError('Download destination appeared while transferring; no overwrite permitted')
    partial.rename(archive)
    return archive.resolve(), True


def install_saved_guard(artifact, output, wrapper_file):
    """Audit guard for this saved-data runner, not a general OS sandbox."""
    artifact, output = Path(artifact).resolve(), Path(output).resolve()
    runtime = {Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve()}
    self_file = Path(wrapper_file).resolve()
    denied = []

    def within(path, folders):
        return any(path == root or path.is_relative_to(root) for root in folders)

    def block(event, kind):
        denied.append({'event': event, 'classification': kind})
        raise PermissionError('Saved verification blocked ' + kind + ': ' + event)

    def path_value(value):
        if isinstance(value, int):
            return None
        try:
            return Path(os.fsdecode(value)).resolve()
        except (TypeError, ValueError, OSError):
            return None

    def guard(event, args):
        if event.startswith('socket.') or event == 'urllib.Request':
            block(event, 'network_access')
        if (event.startswith('subprocess.') or event in
                ('os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn', 'os.posix_spawnp', 'os.exec',
                 'os.startfile', 'os.startfile/2')):
            block(event, 'process_dispatch')
        if event == 'import' and str(args[0]).split('.', 1)[0] in REJECTED_IMPORTS:
            block(event, 'native_application_or_model_import')
        if event == 'open':
            path = path_value(args[0])
            if path is None:
                return
            mode = args[1] if len(args) > 1 else None
            flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
            writing = (isinstance(mode, str) and any(value in mode for value in ('w', 'a', 'x', '+'))
                       or bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))
            if writing:
                if not within(path, {output}) or within(path, {artifact}):
                    block(event, 'write_outside_new_results')
            elif path != self_file and not within(path, {artifact, output, *runtime}):
                block(event, 'read_outside_extracted_evidence_or_runtime')
        if event in ('os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link', 'os.symlink'):
            paths = args[:2] if event in ('os.rename', 'os.link', 'os.symlink') else args[:1]
            for value in paths:
                path = path_value(value)
                if path is not None and (not within(path, {output}) or within(path, {artifact})):
                    block(event, 'mutation_outside_new_results')

    sys.addaudithook(guard)
    return denied


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('reproduced/six-fault'),
                        help='New directory; existing results are never overwritten')
    parser.add_argument('--archive', type=Path, help='Existing checksum-pinned ZIP for fully offline operation')
    parser.add_argument('--full-reconstruction', action='store_true',
                        help='Also reconstruct all recorded scheduler choices, not just the fresh saved trajectories')
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    output = protected_output(args.output, repository)
    wrapper_sha = sha(Path(__file__))
    archive, downloaded = locate_archive(repository, args.archive)
    artifact = output / 'artifact'
    archive_check = verified_extract(archive, artifact)
    (output / 'ARCHIVE_VERIFICATION.json').write_text(json.dumps({
        'status': 'PASS_PINNED_SIX_FAULT_ARCHIVE', **archive_check,
        'downloaded_existing_public_evidence': downloaded, 'new_native_or_model_calls': 0}, indent=2) + '\n')
    checker = artifact / 'verify_artifact.py'
    saved_report = output / 'SAVED_VERIFICATION.json'
    original_argv = sys.argv
    captured = io.StringIO()
    # The native worker/collector entry points are never invoked by this command.
    # All original-source reads after this point must come from the extraction.
    denied = install_saved_guard(artifact, output, Path(__file__))
    try:
        sys.argv = [str(checker), '--output', str(saved_report)]
        if args.full_reconstruction:
            sys.argv.append('--full-reconstruction')
        with redirect_stdout(captured):
            runpy.run_path(str(checker), run_name='__main__')
    finally:
        sys.argv = original_argv
    (output / 'verification_stdout.txt').write_text(captured.getvalue(), encoding='utf-8')
    result = json.loads(saved_report.read_text(encoding='utf-8'))
    require(result['status'] == 'PASS_DISTRIBUTED_SAVED_EVIDENCE', 'Saved evidence verification did not pass')
    require(result['fresh_sealed_trajectories_reconstructed'] == 18
            and result['fresh_physical_calls'] == 1056 and result['physical_attempts'] == 1320,
            'Saved physical/fresh counts differ from the declared study')
    require(not denied, 'Saved verification made a prohibited access attempt')
    full = result['full_recorded_scheduler_reconstruction']
    if args.full_reconstruction:
        require(full is not None and full['trajectories_reconstructed'] == 46656
                and full['decisions_reconstructed'] == 559872, 'Full recorded reconstruction is incomplete')
    report = {'status': 'PASS_SIX_FAULT_SAVED_REPRODUCTION',
        'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'archive': archive_check, 'wrapper_sha256': wrapper_sha,
        'downloaded_existing_public_evidence': downloaded,
        'manifest_files_verified': EXPECTED_MANIFEST_FILES,
        'fresh_saved_trajectories_reconstructed': 18, 'physical_attempts_in_saved_evidence': 1320,
        'fresh_physical_calls_in_saved_evidence': 1056, 'recorded_metric_rows': result['recorded_metric_rows'],
        'full_recorded_reconstruction_requested': args.full_reconstruction,
        'full_recorded_reconstruction': full, 'blocked_access_attempts': denied,
        'application_imports_native_executions_model_or_provider_calls_in_this_run': 0,
        'scope': 'Saved bytes, native contract/receipt consistency and sealed decisions; this is not a new native replication, human review or external application validation.'}
    (output / 'REPRODUCTION_REPORT.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in report.items() if key != 'full_recorded_reconstruction'}, indent=2))
    print('Saved evidence verified. No application, container, model or provider was executed.', flush=True)


if __name__ == '__main__':
    main()
