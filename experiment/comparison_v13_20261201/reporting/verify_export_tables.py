"""Compare plotted anchor tables with the separately implemented interpretation.

Read-only saved-result verification. This invokes no experiment or native test.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math


FIELDS = {
    'mean_pair_detection_fraction': 'mean_pair_recall',
    'mean_introduction_detection_fraction': 'mean_introduction_recall',
    'mean_distinct_case_detected': 'mean_case_once_detection',
    'mean_reference_discordant_alarms': 'mean_discordant_alarms',
    'mean_censored_operations': 'mean_censored_operations',
    'mean_native_requests': 'mean_native_requests',
    'mean_native_requests_per_task': 'mean_native_requests_per_task',
    'mean_profile_requests': 'mean_profile_requests',
    'mean_selected_requests': 'mean_selected_requests'}


def table(path):
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def key(row, frame=None):
    return (row['case_id'], row['method'], frame or row['frame'], row['budget_level'])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_fresh(figures, reference_path):
    reference = table(reference_path)
    lookup = {(row['case_id'], row['method']): row for row in reference}
    plotted = table(figures / 'fresh_confirmation_all_cells.csv')
    if len(lookup) != len(reference) or len(plotted) != 18 or len(reference) != 18:
        raise ValueError('Fresh presentation/reference coverage mismatch')
    seen = set()
    comparisons = 0
    fields = {'native_budget': 'resource_budget', 'actual_fresh_native_task_calls': 'physical_calls',
        'profile_native_task_calls': 'cost_profile_requests', 'selected_native_task_calls': 'cost_selected_requests',
        'detected_fault_introductions': 'detected_fault_introductions',
        'revealing_fault_introductions': 'revealing_fault_introductions',
        'reference_regression_opportunities': 'reference_regression_opportunities',
        'selected_true_regressions': 'selected_true_regressions',
        'detected_true_regressions': 'detected_true_regressions',
        'distinct_case_detected': 'distinct_case_detected',
        'missed_reference_regressions': 'missed_reference_regressions',
        'discordant_alarms': 'reference_discordant_alarms',
        'matching_observations': 'matching_bank_observations',
        'warm_component_seconds': 'cost_total_recorded_warm_component_seconds',
        'cold_component_seconds': 'cost_total_recorded_cold_component_seconds'}
    for row in plotted:
        identity = (row['case_id'], row['method'])
        if identity in seen or identity not in lookup:
            raise ValueError('Missing or duplicated fresh identity')
        seen.add(identity)
        expected = lookup[identity]
        cost_fields = {name: name for name in row if name.startswith('cost_')}
        for plotted_name, reference_name in {**fields, **cost_fields}.items():
            if reference_name not in expected:
                raise ValueError('Fresh cost field absent from finalizer: ' + reference_name)
            if not math.isclose(float(row[plotted_name] or 0), float(expected[reference_name] or 0),
                                rel_tol=1e-10, abs_tol=1e-10):
                raise ValueError('Fresh numeric mismatch: ' + str(identity) + ' ' + plotted_name)
            comparisons += 1
    if seen != set(lookup):
        raise ValueError('Fresh presentation omits a finalized cell')
    return {'fresh_cells': len(seen), 'numeric_comparisons': comparisons,
        'all_exported_cost_fields_checked': True, 'reference_csv_sha256': digest(reference_path),
        'plotted_csv_sha256': digest(figures / 'fresh_confirmation_all_cells.csv')}


def verify(figures, anchors, output, fresh_results=None):
    reference = table(anchors)
    lookup = {key(row): row for row in reference}
    if len(lookup) != len(reference):
        raise ValueError('Duplicate independent interpretation anchor')
    plots = [(row, 'requests') for row in table(figures / 'primary_detection_by_case.csv')]
    plots += [(row, None) for row in table(figures / 'duration_scope_sensitivity_by_case.csv')]
    seen = set()
    for row, frame in plots:
        identity = key(row, frame)
        if identity in seen or identity not in lookup:
            raise ValueError('Missing or duplicate plotted interpretation identity: ' + str(identity))
        seen.add(identity)
        expected = lookup[identity]
        for plotted_name, reference_name in FIELDS.items():
            if not math.isclose(float(row[plotted_name]), float(expected[reference_name]), rel_tol=1e-10, abs_tol=1e-10):
                raise ValueError('Numeric mismatch: ' + str(identity) + ' ' + plotted_name)
    if seen != set(lookup):
        raise ValueError('The primary/duration figures omit an independent interpretation anchor')
    report = {'status': 'PASS_SAVED_ANCHOR_EXPORT_CONSISTENCY',
        'case_method_frame_budget_cells': len(seen), 'numeric_fields_per_cell': len(FIELDS),
        'numeric_comparisons': len(seen) * len(FIELDS),
        'all_three_outcome_levels_checked': True,
        'figures_directory': str(figures.resolve()), 'interpretation_csv_sha256': digest(anchors),
        'plotted_csv_sha256': {name: digest(figures / name) for name in
            ('primary_detection_by_case.csv', 'duration_scope_sensitivity_by_case.csv')},
        'native_or_model_calls': 0,
        'scope': 'Numeric presentation consistency with separately implemented saved-result interpretation; not a rerun or validation of scientific generalizability.'}
    if fresh_results is not None:
        report['fresh_table_consistency'] = verify_fresh(figures, fresh_results)
    with output.open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figures', type=Path, required=True)
    parser.add_argument('--anchors', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fresh-results', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.figures, args.anchors, args.output, args.fresh_results), indent=2))
