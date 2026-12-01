"""Regenerate interpretation tables portably from the distributed saved CSVs.

The original interpretation script is preserved byte-for-byte. Its phase-root
global is rebound to this artifact, and it writes only a new output directory.
This does not regenerate the manually authored FINDINGS.md or run experiments.
"""
from contextlib import redirect_stdout
from datetime import datetime, timezone
import argparse
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New directory for rebuilt CSV tables')
    parser.add_argument('--script', type=Path, help='Optional author-check override; distribution defaults to its included original script')
    args = parser.parse_args()
    destination = args.output.resolve()
    if destination.exists():
        raise FileExistsError('Interpretation reconstruction requires a new output directory')
    protected = [ROOT / name for name in ('engine', 'vanna', 'haystack_rasa', 'METER', 'fresh_confirmation')]
    if destination == ROOT or any(destination == p or destination.is_relative_to(p) for p in protected):
        raise ValueError('Output must be outside frozen execution/native evidence directories')
    script = args.script.resolve() if args.script else ROOT / 'results/interpretation/interpret_results.py'
    if not script.is_file():
        raise FileNotFoundError('The completed artifact must contain results/interpretation/interpret_results.py')
    before = hashlib.sha256(script.read_bytes()).hexdigest()
    namespace = runpy.run_path(str(script))
    function = namespace['main']
    function.__globals__['PHASE'] = ROOT
    original_argv = sys.argv
    captured = io.StringIO()
    try:
        sys.argv = [str(script), '--output', str(destination)]
        with redirect_stdout(captured):
            function()
    finally:
        sys.argv = original_argv
    after = hashlib.sha256(script.read_bytes()).hexdigest()
    if before != after:
        raise ValueError('Original interpretation script changed during reconstruction')
    receipt = {'status': 'PASS_PORTABLE_INTERPRETATION_TABLE_RECONSTRUCTION',
        'rebuilt_at_utc': datetime.now(timezone.utc).isoformat(),
        'preserved_original_script_sha256': before,
        'source_phase_root': str(ROOT), 'output': str(destination),
        'original_script_result': json.loads(captured.getvalue()),
        'new_native_or_model_calls': 0,
        'scope': 'Regenerated saved-CSV descriptive tables only; manually authored findings and original experiment records remain unchanged.'}
    (destination / 'PORTABLE_REBUILD_RECEIPT.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
