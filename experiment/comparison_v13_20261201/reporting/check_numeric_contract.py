"""Bounded synthetic checks of figure denominators and case weighting.

This uses fabricated numbers only. It reads no application or experiment bank.
It does not establish scientific results, graph aesthetics or native behavior.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import importlib.util
import json
import math

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('v13_figure_numeric_checks', ROOT / 'build_figures.py')
figures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(figures)


def fixture():
    protocol = {'case_task_counts': {'SYNTHETIC_A': 4, 'SYNTHETIC_B': 9}, 'replay': {
        'methods': ['CG1'], 'episodes': 12, 'frames': ['requests'],
        'request_budget_multipliers': [12], 'impact_levels': ['observed_native_edges'],
        'profile_reuse': ['exact_state'], 'endpoint_reuse': ['none'],
        'judgment_channels': ['exact'], 'mask_seeds': [1], 'ranking_seeds': [2]}}
    rows = []
    for case, n in protocol['case_task_counts'].items():
        detected = 6 if case == 'SYNTHETIC_A' else 0
        revealing = 6 if case == 'SYNTHETIC_A' else 3
        opportunities = 12 if case == 'SYNTHETIC_A' else 3
        for p in range(3):
            rows.append({'case_id': case, 'codebase': 'synthetic', 'native_pass': str(p),
                'frame': 'requests', 'budget_level': '0', 'impact_level': 'observed_native_edges',
                'profile_reuse': 'exact_state', 'endpoint_reuse': 'none', 'judgment_channel': 'exact',
                'mask_seed': '1', 'ranking_seed': '2', 'method': 'CG1', 'episodes': '12',
                'fresh_native_bridge': 'False', 'budget': str(12 * n),
                'reference_regression_opportunities': str(opportunities),
                'selected_true_regressions': str(detected), 'detected_true_regressions': str(detected),
                'missed_reference_regressions': str(opportunities - detected),
                'detected_fault_introductions': str(detected), 'revealing_fault_introductions': str(revealing),
                'distinct_case_detected': str(int(detected > 0)), 'selected_pairs': str(detected),
                'reference_discordant_alarms': '0', 'selected_nonregression_pairs': '0',
                'cost_native_requests': str(2 * detected), 'cost_profile_requests': '0',
                'cost_selected_requests': str(2 * detected), 'cost_raw_endpoint_cache_hits': '0'})
    return protocol, rows


def run():
    protocol, rows = fixture(); checks = []
    figures.validate_metrics(rows, protocol); checks.append('Complete synthetic factorial accepted')
    table = figures.case_aggregates(rows, ('case_id', 'method'), protocol)
    weighted = figures.equal_case_aggregates(table, ('method',), ('mean_introduction_detection_fraction',))
    assert math.isclose(weighted[0]['mean_introduction_detection_fraction'], .5)
    pooled = sum(r['summed_detected_fault_introductions'] for r in table) / sum(r['summed_revealing_fault_introductions'] for r in table)
    assert math.isclose(pooled, 2 / 3) and not math.isclose(pooled, weighted[0]['mean_introduction_detection_fraction'])
    checks.append('Equal-case detection averaging differs correctly from pooled opportunity weighting')
    assert all(r['discordant_alarm_fraction_among_selected_nonregressions'] is None for r in table)
    checks.append('Zero selected-nonregression denominator remains undefined, not zero')
    bad = []
    altered = deepcopy(rows); altered.pop(); bad.append(('Missing repeated-pass cell rejected', altered))
    altered = deepcopy(rows); altered.append(deepcopy(altered[0])); bad.append(('Duplicate cell rejected', altered))
    altered = deepcopy(rows); altered[0]['reference_discordant_alarms'] = '1'; altered[0]['selected_nonregression_pairs'] = '1'; altered[0]['selected_pairs'] = '7'; bad.append(('Discordant alarm under exact judgments rejected', altered))
    altered = deepcopy(rows); altered[0]['cost_native_requests'] = altered[0]['cost_selected_requests'] = str(int(altered[0]['budget']) + 1); bad.append(('Native allowance overflow rejected', altered))
    altered = deepcopy(rows); altered[0]['missed_reference_regressions'] = '99'; bad.append(('Wrong missed-detection arithmetic rejected', altered))
    for name, sample in bad:
        try:
            figures.validate_metrics(sample, protocol)
        except ValueError:
            checks.append(name)
        else:
            raise AssertionError('Invalid synthetic data accepted: ' + name)
    return {'status': 'PASS_SYNTHETIC_FIGURE_NUMERIC_CHECKS', 'checks': checks,
        'count': len(checks), 'native_or_model_calls': 0, 'actual_experiment_results_generated': False,
        'scope': 'Fabricated numeric fixtures test denominator, coverage and weighting rules only; no result or visual-quality claim.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Use a fresh synthetic-check destination')
    result = run(); text = json.dumps(result, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding='utf-8')
    print(text, end='')
