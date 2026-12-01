"""Audit final report tables against saved CSVs; never dispatch native tasks."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import statistics

ROOT = Path(__file__).resolve().parents[3] / 'experiment/comparison_v13_20261201'
OUT = Path(__file__).resolve().parent


def read_csv(name):
    with (ROOT / name).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    case_rows = read_csv('results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv')
    means = {(r['case_id'], r['frame'], r['method']): r for r in case_rows}
    fields = {'pair': 'mean_detected_true_regressions', 'introduction': 'mean_detected_fault_introductions',
              'case_once': 'mean_case_once_detection'}
    expected = defaultdict(Counter)
    case_ids = {r['case_id'] for r in case_rows}
    codebases = {r['codebase'] for r in case_rows}
    methods = {r['method'] for r in case_rows}
    frames = {r['frame'] for r in case_rows}
    for cid in case_ids:
        for frame in frames:
            cg = means[(cid, frame, 'CG1')]
            for baseline in methods - {'CG1'}:
                reference = means[(cid, frame, baseline)]
                for outcome, field in fields.items():
                    delta = float(cg[field]) - float(reference[field])
                    sign = 'wins' if delta > 1e-12 else 'losses' if delta < -1e-12 else 'ties'
                    expected[(cg['codebase'], frame, baseline, outcome)][sign] += 1
    exported = read_csv('results/CODEBASE_WINS_TIES_LOSSES.csv')
    assert len(exported) == len(expected) == 3 * 3 * 8 * 3 == 216
    seen = set()
    for row in exported:
        key = tuple(row[k] for k in ('codebase', 'frame', 'baseline', 'outcome_level'))
        assert key not in seen; seen.add(key)
        for outcome in ('wins', 'ties', 'losses'):
            assert int(row['case_' + outcome]) == expected[key][outcome]
        assert int(row['distinct_cases']) == sum(expected[key].values())
    code_rows = read_csv('results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv')
    assert len(code_rows) == 81
    for row in code_rows:
        source = [r for r in case_rows if all(r[k] == row[k] for k in ('codebase', 'frame', 'method'))]
        assert len(source) == int(row['distinct_cases'])
        for field in row:
            if field.startswith('mean_'):
                assert abs(float(row[field]) - statistics.fmean(float(r[field]) for r in source)) < 1e-10
    report = (ROOT / 'RESULTS.md').read_text(encoding='utf-8')
    table_rows = [[cell.strip() for cell in line.strip('|').split('|')] for line in report.splitlines() if line.startswith('|')]
    labels = {'CG1': 'CG1', 'budgeted_retest_all': 'Budgeted retest-all', 'profile_free_history': 'Profile-free history'}
    names = {'HAYSTACK_AGENT_OPTIONAL_PROMPT': 'Haystack: optional Agent prompt',
             'HAYSTACK_JOINED_DEFAULT': 'Haystack: joined defaults', 'RASA_SQL_TRACKER_EVENT_ORDER': 'Rasa: indexed SQL tracker',
             'VANNA_HISTORY_OPTIONAL_FIGURE': 'Vanna: optional history figure', 'VANNA_REDRAW_CHART_INSTRUCTIONS': 'Vanna: instructed redraw',
             'VANNA_TEXT_MEMORY_DISCRIMINATION': 'Vanna: mixed memory'}
    fresh = read_csv('results/FRESH_POLICY_CONFIRMATION.csv')
    assert len(fresh) == 18
    for row in fresh:
        expected_row = [names[row['case_id']], labels[row['method']], row['physical_calls'] + '/' + row['resource_budget'],
                        row['detected_true_regressions'] + '/' + row['reference_regression_opportunities'],
                        row['detected_fault_introductions'] + '/' + row['fault_introductions'], row['distinct_case_detected'],
                        row['reference_discordant_alarms']]
        assert table_rows.count(expected_row) == 1
    for method, label in labels.items():
        source = [r for r in fresh if r['method'] == method]
        total = lambda key: sum(int(float(r.get(key) or 0)) for r in source)
        expected_row = [label, str(total('physical_calls')), str(total('cost_profile_requests')),
                        str(total('distinct_case_detected')) + '/6', str(total('detected_fault_introductions')) + '/' + str(total('fault_introductions')),
                        str(total('detected_true_regressions')) + '/' + str(total('reference_regression_opportunities')),
                        str(total('reference_discordant_alarms'))]
        assert table_rows.count(expected_row) == 1
    all_labels = {'always_combined': 'Always combined', 'budgeted_retest_all': 'Budgeted retest-all', 'seeded_random': 'Seeded random'}
    for codebase in sorted(codebases):
        for method, label in all_labels.items():
            expected_row = [codebase, label]
            for level in ('pair', 'introduction', 'case_once'):
                c = expected[(codebase, 'requests', method, level)]
                expected_row.append(' / '.join(str(c[k]) for k in ('wins', 'ties', 'losses')))
            assert table_rows.count(expected_row) == 1
    assert 'in 319 of 1,728 matched worlds, is dominated in 544, trades off in 813' in report
    assert '| CG1 | 352 | 264 | 6/6 | 12/12 | 17/26 | 0 |' in report
    assert 'not independent faults or a deployment selection rule' in report
    assert 'does not validate every replay duration/noise/reuse regime' in report
    assert 'no robust\nadditional CG1 advantage' in report
    receipt = {'status': 'PASS_FINAL_REPORT_FRESH_TABLES_AND_ALL216_CODEBASE_WTL_ROWS',
               'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'codebase_wtl_rows_independently_recomputed': len(exported),
               'complete_codebase_mean_rows_checked': len(code_rows), 'fresh_cell_markdown_rows_checked': 18,
               'fresh_method_aggregate_markdown_rows_checked': 3, 'displayed_codebase_wtl_markdown_rows_checked': 9,
               'cg1_fresh_pair_recognitions': 17, 'each_baseline_fresh_pair_recognitions': 26,
               'each_method_cases_found': 6, 'each_method_authored_introductions_found': 12,
               'report_sha256': sha(ROOT / 'RESULTS.md'), 'writer_sha256': sha(ROOT / 'reporting/write_results.py'),
               'codebase_wtl_sha256': sha(ROOT / 'results/CODEBASE_WINS_TIES_LOSSES.csv'),
               'new_native_model_calls': 0, 'full_gzip_stream_read': False,
               'scope': 'Detection-only signs of case means are separate from joint cost/alarm dominance. Saved-result correctness is not external validation.'}
    (OUT / 'FINAL_REPORT_ARITHMETIC_AUDIT.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
