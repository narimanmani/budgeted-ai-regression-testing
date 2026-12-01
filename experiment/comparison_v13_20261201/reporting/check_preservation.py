"""Rehash the pre-extension protected files in an original research workspace.

Read-only; installed old environments are never imported or modified. This is
separate from portable saved-result verification, which omits those old files.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import time


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', required=True, type=Path)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Choose a new preservation receipt')
    started = time.perf_counter()
    workspace = args.workspace.resolve()
    baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
    changed = []
    for name, expected in baseline.items():
        path = (workspace / name).resolve()
        if not path.is_relative_to(workspace):
            raise ValueError('Protected file escapes original workspace')
        if not path.is_file():
            changed.append({'path': name, 'classification': 'MISSING'})
        elif sha(path) != expected:
            changed.append({'path': name, 'classification': 'HASH_CHANGED'})
    result = {'status': 'PASS_PROTECTED_PRIOR_EVIDENCE_PRESERVED' if not changed else 'FAIL_PRIOR_EVIDENCE_CHANGED',
              'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'protected_files': len(baseline), 'changed_or_missing_files': changed,
              'baseline_sha256': sha(args.baseline), 'elapsed_seconds': time.perf_counter() - started,
              'new_application_imports_or_native_or_model_calls': 0,
              'scope': 'Every byte commitment in the pre-extension protected baseline; not a claim about unlisted files.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2, sort_keys=True))
    if changed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
